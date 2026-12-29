from datetime import timedelta
from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from campus_connect.permissions import IsHostelPartnerOrAdmin
from campus_connect.utils import is_admin_user
from community.utils import notify_user
from moderation.models import PlatformSetting
from .models import (
    Hostel, HostelBooking, HostelEnquiry,
    HostelMaintenanceRequest, HostelReview, RoommateProfile,
)
from .serializers import (
    HostelBookingSerializer, HostelEnquirySerializer,
    HostelMaintenanceRequestSerializer, HostelReviewSerializer,
    HostelSerializer, RoommateProfileSerializer,
)


def release_expired_bookings():
    """Expire unpaid temporary holds past expires_at and restore room availability (FR-11)."""
    expired = HostelBooking.objects.filter(status='pending', expires_at__lt=timezone.now()).select_related('hostel')
    for booking in expired:
        booking.status = 'expired'
        booking.save(update_fields=['status'])
        hostel = booking.hostel
        if hostel.available_rooms < hostel.total_rooms:
            hostel.available_rooms += 1
            hostel.save(update_fields=['available_rooms'])


class HostelListCreateView(generics.ListCreateAPIView):
    serializer_class = HostelSerializer

    def get_permissions(self):
        if self.request.method == 'POST':
            return [IsHostelPartnerOrAdmin()]
        return [AllowAny()]

    def get_queryset(self):
        release_expired_bookings()
        qs = Hostel.objects.filter(is_active=True).order_by('id')

        # Allow owners/admins to see their deactivated hostels if ?include_inactive=1
        if self.request.query_params.get('include_inactive') == '1' and self.request.user.is_authenticated:
            if is_admin_user(self.request.user):
                qs = Hostel.objects.all()
            else:
                qs = Hostel.objects.filter(Q(is_active=True) | Q(owner=self.request.user))

        p = self.request.query_params
        if p.get('search'):
            q = p['search'].strip()
            qs = qs.filter(Q(name__icontains=q) | Q(area__icontains=q) | Q(address__icontains=q) | Q(description__icontains=q))
        if p.get('min_price'):
            qs = qs.filter(price_per_month__gte=p['min_price'])
        if p.get('max_price'):
            qs = qs.filter(price_per_month__lte=p['max_price'])
        if p.get('max_distance'):
            qs = qs.filter(distance_km__lte=p['max_distance'])
        if p.get('hostel_type') and p['hostel_type'] != 'all':
            qs = qs.filter(hostel_type=p['hostel_type'])
        if p.get('room_type') and p['room_type'] != 'all':
            qs = qs.filter(room_type=p['room_type'])
        if p.get('available_only') == 'true':
            qs = qs.filter(available_rooms__gt=0)
        if p.get('verified_only') == 'true':
            qs = qs.filter(is_verified=True)
        if p.get('amenities'):
            for amenity in [a.strip() for a in p['amenities'].split(',') if a.strip()]:
                qs = qs.filter(amenities__icontains=amenity)

        sort = p.get('sort')
        if sort == 'price_asc':
            qs = qs.order_by('price_per_month')
        elif sort == 'price_desc':
            qs = qs.order_by('-price_per_month')
        elif sort == 'distance':
            qs = qs.order_by('distance_km')

        if sort == 'rating':
            items = list(qs)
            items.sort(key=lambda h: (h.average_rating or 0), reverse=True)
            return items
        return qs

    def perform_create(self, serializer):
        user = self.request.user
        verified = is_admin_user(user) or bool(user.is_partner_verified)
        serializer.save(owner=user, is_verified=verified)


class HostelDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Hostel.objects.all()
    serializer_class = HostelSerializer

    def get_permissions(self):
        if self.request.method in ('PUT', 'PATCH', 'DELETE'):
            return [IsAuthenticated()]
        return [AllowAny()]

    def get_object(self):
        release_expired_bookings()
        obj = super().get_object()
        if not obj.is_active:
            user = self.request.user
            if not (user.is_authenticated and (is_admin_user(user) or obj.owner_id == user.id)):
                raise PermissionDenied('This hostel listing is inactive.')
        return obj

    def perform_update(self, serializer):
        obj = self.get_object()
        if not (is_admin_user(self.request.user) or obj.owner_id == self.request.user.id):
            raise PermissionDenied('Only the hostel owner or admin can modify this hostel.')
        serializer.save()

    def perform_destroy(self, instance):
        if not (is_admin_user(self.request.user) or instance.owner_id == self.request.user.id):
            raise PermissionDenied('Only the hostel owner or admin can deactivate this hostel.')
        instance.is_active = False
        instance.save(update_fields=['is_active'])


@api_view(['GET'])
@permission_classes([AllowAny])
def compare_hostels(request):
    """Compare up to 3 hostels side by side (FR-53)."""
    ids_raw = (request.query_params.get('ids') or '').strip()
    if not ids_raw:
        return Response({'error': 'Provide ids query parameter, e.g. ?ids=1,2,3'}, status=status.HTTP_400_BAD_REQUEST)
    try:
        id_list = [int(x.strip()) for x in ids_raw.split(',') if x.strip()]
    except ValueError:
        return Response({'error': 'Invalid hostel ids.'}, status=status.HTTP_400_BAD_REQUEST)
    if len(id_list) > 3:
        return Response({'error': 'You can compare up to 3 hostels at once.'}, status=status.HTTP_400_BAD_REQUEST)

    hostels = Hostel.objects.filter(id__in=id_list, is_active=True)
    return Response(HostelSerializer(hostels, many=True).data)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def book_hostel(request):
    """Create a temporary hostel room reservation hold with configurable deposit & expiry (FR-11, FR-12)."""
    release_expired_bookings()
    hostel_id = request.data.get('hostel_id')
    check_in_date = request.data.get('check_in_date')
    duration_months = int(request.data.get('duration_months', 1))

    if not hostel_id or not check_in_date:
        return Response({'error': 'hostel_id and check_in_date are required.'}, status=status.HTTP_400_BAD_REQUEST)

    hostel = get_object_or_404(Hostel, id=hostel_id, is_active=True)
    if hostel.available_rooms <= 0:
        return Response({'error': 'No rooms currently available.'}, status=status.HTTP_400_BAD_REQUEST)

    cfg = PlatformSetting.get_solo()
    total_amount = float(hostel.price_per_month) * max(1, duration_months)
    expires_at = timezone.now() + timedelta(minutes=30)

    booking = HostelBooking.objects.create(
        user=request.user,
        hostel=hostel,
        check_in_date=check_in_date,
        duration_months=duration_months,
        total_amount=total_amount,
        reservation_fee=cfg.booking_deposit_amount,
        cancellation_policy=cfg.cancellation_policy,
        expires_at=expires_at,
    )
    hostel.available_rooms -= 1
    hostel.save(update_fields=['available_rooms'])

    notify_user(
        request.user,
        'booking',
        'Room Hold Created',
        f'Temporary hold for {hostel.name} created (deposit INR {int(cfg.booking_deposit_amount)}). Expires in 30 minutes.',
    )
    return Response({
        'booking_id': booking.id,
        'message': 'Room reservation hold created.',
        'reservation_fee': float(booking.reservation_fee),
        'cancellation_policy': booking.cancellation_policy,
        'expires_at': expires_at,
        'total_amount': total_amount,
    }, status=status.HTTP_201_CREATED)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def booking_action(request, pk, action):
    """Confirm or cancel a hostel booking hold."""
    release_expired_bookings()
    booking = get_object_or_404(HostelBooking, pk=pk)
    if booking.user != request.user and not is_admin_user(request.user):
        return Response({'error': 'Permission denied.'}, status=status.HTTP_403_FORBIDDEN)

    if action == 'confirm':
        if booking.status != 'pending':
            return Response({'error': f'Cannot confirm booking in status {booking.status}.'}, status=status.HTTP_400_BAD_REQUEST)
        booking.status = 'confirmed'
        booking.save(update_fields=['status'])
        return Response(HostelBookingSerializer(booking).data)

    if action == 'cancel':
        if booking.status in ('cancelled', 'expired'):
            return Response({'error': f'Booking is already {booking.status}.'}, status=status.HTTP_400_BAD_REQUEST)
        booking.status = 'cancelled'
        booking.save(update_fields=['status'])
        if booking.hostel.available_rooms < booking.hostel.total_rooms:
            booking.hostel.available_rooms += 1
            booking.hostel.save(update_fields=['available_rooms'])
        return Response(HostelBookingSerializer(booking).data)

    return Response({'error': 'Unknown action.'}, status=status.HTTP_400_BAD_REQUEST)


class UserBookingsView(generics.ListAPIView):
    serializer_class = HostelBookingSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        release_expired_bookings()
        return HostelBooking.objects.filter(user=self.request.user).order_by('-booking_date')


@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def hostel_enquiries_for_hostel(request, hostel_id):
    """Student submits enquiry (POST) or hostel owner views enquiries for their hostel (GET) (FR-10, FR-56)."""
    hostel = get_object_or_404(Hostel, pk=hostel_id, is_active=True)

    if request.method == 'POST':
        serializer = HostelEnquirySerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        enquiry = serializer.save(student=request.user, hostel=hostel)
        if hostel.owner:
            notify_user(
                hostel.owner,
                'enquiry',
                'New Hostel Enquiry',
                f'{request.user.username} enquired about {hostel.name}.',
            )
        return Response(HostelEnquirySerializer(enquiry).data, status=status.HTTP_201_CREATED)

    if not (is_admin_user(request.user) or hostel.owner_id == request.user.id):
        return Response({'error': 'Only this hostel owner or an admin can view its enquiries.'}, status=status.HTTP_403_FORBIDDEN)
    return Response(HostelEnquirySerializer(hostel.enquiries.all(), many=True).data)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def enquiries_inbox(request):
    """List enquiries belonging to current user (as student or as hostel owner)."""
    user = request.user
    if is_admin_user(user):
        qs = HostelEnquiry.objects.all()
    elif user.user_type == 'hostel_owner':
        qs = HostelEnquiry.objects.filter(Q(hostel__owner=user) | Q(student=user))
    else:
        qs = HostelEnquiry.objects.filter(student=user)
    return Response(HostelEnquirySerializer(qs, many=True).data)


@api_view(['GET', 'PATCH'])
@permission_classes([IsAuthenticated])
def enquiry_detail_reply(request, pk):
    """Owner answers enquiry & updates status; non-owners get 403 (FR-56, AC-12)."""
    enquiry = get_object_or_404(HostelEnquiry, pk=pk)
    is_owner = enquiry.hostel.owner_id == request.user.id
    is_student = enquiry.student_id == request.user.id

    if request.method == 'GET':
        if not (is_owner or is_student or is_admin_user(request.user)):
            return Response({'error': 'Access denied.'}, status=status.HTTP_403_FORBIDDEN)
        return Response(HostelEnquirySerializer(enquiry).data)

    if not (is_owner or is_admin_user(request.user)):
        return Response({'error': 'Only the owning hostel manager can answer this enquiry.'}, status=status.HTTP_403_FORBIDDEN)

    reply = (request.data.get('owner_reply') or '').strip()
    new_status = request.data.get('status', 'replied')
    if new_status not in ('pending', 'replied', 'accepted', 'declined'):
        return Response({'error': 'Invalid enquiry status.'}, status=status.HTTP_400_BAD_REQUEST)

    if reply:
        enquiry.owner_reply = reply
        enquiry.replied_at = timezone.now()
    enquiry.status = new_status
    enquiry.save()

    notify_user(
        enquiry.student,
        'enquiry',
        f'Enquiry Update: {enquiry.hostel.name}',
        f'Status: {enquiry.status}. {enquiry.owner_reply[:100]}',
    )
    return Response(HostelEnquirySerializer(enquiry).data)


class HostelReviewListCreateView(generics.ListCreateAPIView):
    serializer_class = HostelReviewSerializer

    def get_permissions(self):
        if self.request.method == 'POST':
            return [IsAuthenticated()]
        return [AllowAny()]

    def get_queryset(self):
        return HostelReview.objects.filter(hostel_id=self.kwargs['hostel_id'], moderation_status='approved')

    def perform_create(self, serializer):
        hostel = get_object_or_404(Hostel, pk=self.kwargs['hostel_id'], is_active=True)
        if hostel.owner_id == self.request.user.id:
            raise ValidationError({'error': 'You cannot review your own hostel listing.'})
        if HostelReview.objects.filter(user=self.request.user, hostel=hostel).exists():
            raise ValidationError({'error': 'You have already reviewed this hostel.'})
        serializer.save(user=self.request.user, hostel=hostel)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def reply_to_hostel_review(request, review_id):
    """Allow hostel owner to post ONE public reply without editing or deleting the student's review (FR-60)."""
    review = get_object_or_404(HostelReview, pk=review_id)
    if review.hostel.owner_id != request.user.id and not is_admin_user(request.user):
        return Response({'error': 'Only the hostel owner can reply to reviews on their hostel.'}, status=status.HTTP_403_FORBIDDEN)
    if review.owner_reply:
        return Response({'error': 'Owner reply has already been posted and cannot be replaced.'}, status=status.HTTP_400_BAD_REQUEST)

    reply_text = (request.data.get('owner_reply') or '').strip()
    if not reply_text:
        return Response({'error': 'Reply text is required.'}, status=status.HTTP_400_BAD_REQUEST)

    review.owner_reply = reply_text
    review.owner_replied_at = timezone.now()
    review.save(update_fields=['owner_reply', 'owner_replied_at'])
    return Response(HostelReviewSerializer(review).data)


@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def maintenance_requests_view(request):
    """Privacy-controlled hostel maintenance tickets (FR-40)."""
    if request.method == 'GET':
        user = request.user
        if is_admin_user(user):
            qs = HostelMaintenanceRequest.objects.all()
        elif user.user_type == 'hostel_owner':
            qs = HostelMaintenanceRequest.objects.filter(Q(hostel__owner=user) | Q(resident=user))
        else:
            qs = HostelMaintenanceRequest.objects.filter(resident=user)
        return Response(HostelMaintenanceRequestSerializer(qs, many=True).data)

    serializer = HostelMaintenanceRequestSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    ticket = serializer.save(resident=request.user)
    if ticket.hostel.owner and ticket.consent_shared_with_warden:
        notify_user(ticket.hostel.owner, 'community', 'Maintenance Request', f'Room {ticket.room_number} at {ticket.hostel.name}: {ticket.category}')
    return Response(HostelMaintenanceRequestSerializer(ticket).data, status=status.HTTP_201_CREATED)


@api_view(['PATCH'])
@permission_classes([IsAuthenticated])
def maintenance_update(request, pk):
    ticket = get_object_or_404(HostelMaintenanceRequest, pk=pk)
    if ticket.hostel.owner_id != request.user.id and not is_admin_user(request.user):
        return Response({'error': 'Only hostel manager or admin can update maintenance status.'}, status=status.HTTP_403_FORBIDDEN)
    new_status = request.data.get('status', ticket.status)
    if new_status in ('open', 'in_progress', 'resolved'):
        ticket.status = new_status
    if 'owner_note' in request.data:
        ticket.owner_note = request.data['owner_note']
    ticket.save()
    notify_user(ticket.resident, 'community', 'Maintenance Update', f'Ticket #{ticket.id} is now {ticket.status}.')
    return Response(HostelMaintenanceRequestSerializer(ticket).data)


@api_view(['GET', 'POST', 'DELETE'])
@permission_classes([IsAuthenticated])
def roommate_discovery_view(request):
    """Opt-in student roommate finder with explicit visibility consent (FR-40)."""
    if request.method == 'GET':
        qs = RoommateProfile.objects.filter(consent_visible=True, is_active=True)
        return Response(RoommateProfileSerializer(qs, many=True).data)

    if request.method == 'DELETE':
        RoommateProfile.objects.filter(user=request.user).delete()
        return Response({'message': 'Roommate profile removed.'})

    profile, _ = RoommateProfile.objects.get_or_create(user=request.user)
    serializer = RoommateProfileSerializer(profile, data=request.data, partial=True)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    serializer.save()
    return Response(serializer.data)
