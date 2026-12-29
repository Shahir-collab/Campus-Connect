from datetime import timedelta
from django.conf import settings
from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.decorators import api_view, parser_classes, permission_classes
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from campus_connect.utils import is_admin_user, validate_and_save_image
from community.utils import notify_user
from moderation.models import PlatformSetting
from .models import MarketplaceInterest, MarketplaceItem, MeetupSpot
from .serializers import MarketplaceInterestSerializer, MarketplaceItemSerializer, MeetupSpotSerializer


def expire_stale_listings():
    """Automatically mark listings past 60-day expiry window as expired (FR-64)."""
    MarketplaceItem.objects.filter(status='available', expires_at__lt=timezone.now()).update(status='expired')


class MarketplaceItemListView(generics.ListCreateAPIView):
    serializer_class = MarketplaceItemSerializer

    def get_permissions(self):
        if self.request.method == 'POST':
            return [IsAuthenticated()]
        return [AllowAny()]

    def get_queryset(self):
        expire_stale_listings()
        qs = MarketplaceItem.objects.filter(status='available')
        p = self.request.query_params
        if p.get('include_all') == '1' and self.request.user.is_authenticated:
            qs = MarketplaceItem.objects.filter(Q(status='available') | Q(seller=self.request.user))

        if p.get('search'):
            q = p['search'].strip()
            qs = qs.filter(Q(title__icontains=q) | Q(description__icontains=q))
        if p.get('category') and p['category'] != 'all':
            qs = qs.filter(category=p['category'])
        if p.get('listing_type') and p['listing_type'] != 'all':
            qs = qs.filter(listing_type=p['listing_type'])
        if p.get('condition') and p['condition'] != 'all':
            qs = qs.filter(condition__iexact=p['condition'])
        if p.get('min_price'):
            qs = qs.filter(price__gte=p['min_price'])
        if p.get('max_price'):
            qs = qs.filter(price__lte=p['max_price'])

        sort = p.get('sort', 'newest')
        if sort == 'price_asc':
            return qs.order_by('price')
        if sort == 'price_desc':
            return qs.order_by('-price')
        return qs.order_by('-created_at')

    def perform_create(self, serializer):
        images = self.request.data.get('images', [])
        if isinstance(images, list) and len(images) > settings.MAX_IMAGES_PER_LISTING:
            raise ValidationError({'images': f'Maximum {settings.MAX_IMAGES_PER_LISTING} images allowed per listing.'})
        days = PlatformSetting.get_solo().listing_expiry_days
        serializer.save(seller=self.request.user, expires_at=timezone.now() + timedelta(days=days))


class MarketplaceItemDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = MarketplaceItem.objects.all()
    serializer_class = MarketplaceItemSerializer

    def get_permissions(self):
        if self.request.method in ('PUT', 'PATCH', 'DELETE'):
            return [IsAuthenticated()]
        return [AllowAny()]

    def perform_update(self, serializer):
        obj = self.get_object()
        if not (is_admin_user(self.request.user) or obj.seller_id == self.request.user.id):
            raise PermissionDenied('Only the seller or an administrator can edit this listing.')
        serializer.save()

    def perform_destroy(self, instance):
        if not (is_admin_user(self.request.user) or instance.seller_id == self.request.user.id):
            raise PermissionDenied('Only the seller or an administrator can delete this listing.')
        instance.delete()


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def renew_listing(request, pk):
    """Renew an expiring or expired listing for another 60 days (FR-64)."""
    item = get_object_or_404(MarketplaceItem, pk=pk)
    if item.seller != request.user and not is_admin_user(request.user):
        return Response({'error': 'Only the seller can renew this listing.'}, status=status.HTTP_403_FORBIDDEN)
    if item.status == 'removed':
        return Response({'error': 'Moderated listings cannot be renewed.'}, status=status.HTTP_400_BAD_REQUEST)

    days = PlatformSetting.get_solo().listing_expiry_days
    item.expires_at = timezone.now() + timedelta(days=days)
    if item.status in ('expired', 'unavailable'):
        item.status = 'available'
    item.save(update_fields=['expires_at', 'status'])
    return Response(MarketplaceItemSerializer(item, context={'request': request}).data)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
@parser_classes([MultiPartParser, FormParser])
def upload_listing_image(request):
    """Validate and upload a listing image (<=5MB, JPEG/PNG/WEBP)."""
    file_obj = request.FILES.get('image')
    url = validate_and_save_image(file_obj, subdir='marketplace')
    return Response({'url': url}, status=status.HTTP_201_CREATED)


class UserItemsView(generics.ListAPIView):
    serializer_class = MarketplaceItemSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return MarketplaceItem.objects.filter(seller=self.request.user)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def express_interest(request):
    """Send a private enquiry on a deal without exposing contact details publicly (FR-17)."""
    item_id = request.data.get('item_id')
    message = (request.data.get('message') or '').strip()
    offered_price = request.data.get('offered_price')

    item = get_object_or_404(MarketplaceItem, id=item_id, status='available')
    if item.seller == request.user:
        return Response({'error': 'Cannot express interest in your own listing.'}, status=status.HTTP_400_BAD_REQUEST)

    interest, created = MarketplaceInterest.objects.get_or_create(
        buyer=request.user,
        item=item,
        defaults={'message': message, 'offered_price': offered_price},
    )
    if not created:
        interest.message = message
        interest.offered_price = offered_price
        interest.save()

    notify_user(
        item.seller,
        'enquiry',
        f'Deal Enquiry: {item.title}',
        f'{request.user.username} sent an enquiry: {message[:90]}',
    )
    return Response(MarketplaceInterestSerializer(interest).data, status=status.HTTP_201_CREATED)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def marketplace_enquiries(request):
    qs = MarketplaceInterest.objects.filter(Q(buyer=request.user) | Q(item__seller=request.user))
    return Response(MarketplaceInterestSerializer(qs, many=True).data)


@api_view(['PATCH'])
@permission_classes([IsAuthenticated])
def marketplace_enquiry_reply(request, pk):
    enquiry = get_object_or_404(MarketplaceInterest, pk=pk)
    if enquiry.item.seller != request.user and not is_admin_user(request.user):
        return Response({'error': 'Only the seller can reply to this enquiry.'}, status=status.HTTP_403_FORBIDDEN)
    new_status = request.data.get('status', 'replied')
    if new_status in ('sent', 'replied', 'accepted', 'declined'):
        enquiry.status = new_status
    if 'seller_reply' in request.data:
        enquiry.seller_reply = request.data['seller_reply']
    enquiry.save()
    notify_user(enquiry.buyer, 'enquiry', f'Seller Replied: {enquiry.item.title}', enquiry.seller_reply or f'Status: {enquiry.status}')
    return Response(MarketplaceInterestSerializer(enquiry).data)


@api_view(['GET'])
@permission_classes([AllowAny])
def prohibited_policy(request):
    cfg = PlatformSetting.get_solo()
    return Response({
        'prohibited_items_policy': cfg.prohibited_items_policy,
        'listing_expiry_days': cfg.listing_expiry_days,
        'max_images_per_listing': settings.MAX_IMAGES_PER_LISTING,
        'max_image_size_mb': 5,
    })


@api_view(['GET'])
@permission_classes([AllowAny])
def meetup_spots_list(request):
    spots = MeetupSpot.objects.filter(is_active=True)
    return Response(MeetupSpotSerializer(spots, many=True).data)
