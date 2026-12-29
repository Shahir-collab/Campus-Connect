from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from campus_connect.permissions import IsBusinessPartnerOrAdmin
from campus_connect.utils import CUCEK_LAT, CUCEK_LNG, CUCEK_RADIUS_KM, haversine_km, is_admin_user
from community.models import SavedItem
from .models import BusStop, Business, CampusFacility, Canteen, MenuItem, Offer, PlaceReview
from .serializers import (
    BusStopSerializer, BusinessSerializer, CampusFacilitySerializer,
    CanteenSerializer, MenuItemSerializer, OfferSerializer, PlaceReviewSerializer,
)


class BusinessListCreateView(generics.ListCreateAPIView):
    serializer_class = BusinessSerializer

    def get_permissions(self):
        if self.request.method == 'POST':
            return [IsBusinessPartnerOrAdmin()]
        return [AllowAny()]

    def get_queryset(self):
        qs = Business.objects.filter(is_active=True)
        if self.request.query_params.get('include_inactive') == '1' and self.request.user.is_authenticated:
            if is_admin_user(self.request.user):
                qs = Business.objects.all()
            else:
                qs = Business.objects.filter(Q(is_active=True) | Q(owner=self.request.user))

        p = self.request.query_params
        if p.get('category') and p['category'] != 'all':
            qs = qs.filter(category=p['category'])
        if p.get('search'):
            q = p['search'].strip()
            qs = qs.filter(Q(name__icontains=q) | Q(description__icontains=q) | Q(address__icontains=q))
        if p.get('has_offers') == 'true':
            today = timezone.now().date()
            qs = qs.filter(offers__is_active=True, offers__start_date__lte=today, offers__end_date__gte=today).distinct()

        max_radius = float(p.get('radius_km') or 15)
        items = list(qs)
        items = [b for b in items if (b.distance_km or 0) <= max_radius]
        items.sort(key=lambda b: (not b.is_popular, b.distance_km or 99))
        return items

    def perform_create(self, serializer):
        user = self.request.user
        verified = is_admin_user(user) or bool(user.is_partner_verified)
        serializer.save(owner=user, is_verified=verified)


class BusinessDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Business.objects.all()
    serializer_class = BusinessSerializer

    def get_permissions(self):
        if self.request.method in ('PUT', 'PATCH', 'DELETE'):
            return [IsAuthenticated()]
        return [AllowAny()]

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        if not instance.is_active:
            if not (request.user.is_authenticated and (is_admin_user(request.user) or instance.owner_id == request.user.id)):
                raise PermissionDenied('This place profile is inactive.')
        instance.view_count += 1
        instance.save(update_fields=['view_count'])
        return Response(self.get_serializer(instance).data)

    def perform_update(self, serializer):
        obj = self.get_object()
        if not (is_admin_user(self.request.user) or obj.owner_id == self.request.user.id):
            raise PermissionDenied('Only the business owner or admin can edit this place.')
        serializer.save()

    def perform_destroy(self, instance):
        if not (is_admin_user(self.request.user) or instance.owner_id == self.request.user.id):
            raise PermissionDenied('Only the business owner or admin can deactivate this place.')
        instance.is_active = False
        instance.save(update_fields=['is_active'])


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def business_analytics(request, pk):
    """Aggregated partner analytics without exposing individual users (FR-61)."""
    place = get_object_or_404(Business, pk=pk)
    if place.owner_id != request.user.id and not is_admin_user(request.user):
        return Response({'error': 'Only the owning business partner or admin can view analytics.'}, status=status.HTTP_403_FORBIDDEN)

    save_count = SavedItem.objects.filter(item_type='place', item_id=place.id).count()
    today = timezone.now().date()
    active_offers = place.offers.filter(is_active=True, start_date__lte=today, end_date__gte=today).count()
    return Response({
        'business_id': place.id,
        'business_name': place.name,
        'views': place.view_count,
        'saves': save_count,
        'review_count': place.review_count,
        'average_rating': place.average_rating,
        'active_offers': active_offers,
        'note': 'Aggregated counts only — no individual student identities are exposed.',
    })


class PlaceReviewListCreateView(generics.ListCreateAPIView):
    serializer_class = PlaceReviewSerializer

    def get_permissions(self):
        if self.request.method == 'POST':
            return [IsAuthenticated()]
        return [AllowAny()]

    def get_queryset(self):
        return PlaceReview.objects.filter(business_id=self.kwargs['business_id'], moderation_status='approved')

    def perform_create(self, serializer):
        place = get_object_or_404(Business, pk=self.kwargs['business_id'], is_active=True)
        if place.owner_id == self.request.user.id:
            raise ValidationError({'error': 'You cannot review your own business profile.'})
        if PlaceReview.objects.filter(user=self.request.user, business=place).exists():
            raise ValidationError({'error': 'You have already reviewed this place.'})
        serializer.save(user=self.request.user, business=place)


@api_view(['GET', 'POST'])
@permission_classes([AllowAny])
def offers_list_create(request):
    if request.method == 'GET':
        today = timezone.now().date()
        qs = Offer.objects.filter(is_active=True, end_date__gte=today).select_related('business')
        return Response(OfferSerializer(qs, many=True).data)

    if not request.user.is_authenticated:
        return Response({'error': 'Authentication required.'}, status=status.HTTP_401_UNAUTHORIZED)
    business_id = request.data.get('business')
    business = get_object_or_404(Business, pk=business_id)
    if business.owner_id != request.user.id and not is_admin_user(request.user):
        return Response({'error': 'Only the owning business partner or admin can publish offers.'}, status=status.HTTP_403_FORBIDDEN)

    serializer = OfferSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    offer = serializer.save()
    return Response(OfferSerializer(offer).data, status=status.HTTP_201_CREATED)


@api_view(['PATCH', 'DELETE'])
@permission_classes([IsAuthenticated])
def offer_detail(request, pk):
    offer = get_object_or_404(Offer, pk=pk)
    if offer.business.owner_id != request.user.id and not is_admin_user(request.user):
        return Response({'error': 'Permission denied.'}, status=status.HTTP_403_FORBIDDEN)
    if request.method == 'DELETE':
        offer.is_active = False
        offer.save(update_fields=['is_active'])
        return Response({'message': 'Offer deactivated.'})
    serializer = OfferSerializer(offer, data=request.data, partial=True)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    serializer.save()
    return Response(serializer.data)


class CampusFacilityListView(generics.ListAPIView):
    queryset = CampusFacility.objects.all().order_by('facility_type', 'name')
    serializer_class = CampusFacilitySerializer
    permission_classes = [AllowAny]


class BusStopListView(generics.ListAPIView):
    queryset = BusStop.objects.all().order_by('name')
    serializer_class = BusStopSerializer
    permission_classes = [AllowAny]


class CanteenListView(generics.ListAPIView):
    queryset = Canteen.objects.filter(is_active=True)
    serializer_class = CanteenSerializer
    permission_classes = [AllowAny]


@api_view(['POST', 'PATCH'])
@permission_classes([IsBusinessPartnerOrAdmin])
def canteen_menu_manage(request, canteen_id):
    """Maintain canteen menu items and availability (FR-28)."""
    canteen = get_object_or_404(Canteen, pk=canteen_id)
    if request.method == 'POST':
        serializer = MenuItemSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        item = serializer.save(canteen=canteen)
        return Response(MenuItemSerializer(item).data, status=status.HTTP_201_CREATED)

    item_id = request.data.get('id')
    item = get_object_or_404(MenuItem, pk=item_id, canteen=canteen)
    serializer = MenuItemSerializer(item, data=request.data, partial=True)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    serializer.save()
    return Response(serializer.data)


@api_view(['GET'])
@permission_classes([AllowAny])
def nearby_places(request):
    """Return CUCEK campus center, ~5km radius places, facilities, static transit, and canteens (FR-20 to FR-28, AC-04)."""
    lat = float(request.query_params.get('lat') or CUCEK_LAT)
    lng = float(request.query_params.get('lng') or CUCEK_LNG)
    radius_km = float(request.query_params.get('radius') or CUCEK_RADIUS_KM)

    businesses = []
    for b in Business.objects.filter(is_active=True):
        d = haversine_km(lat, lng, b.latitude, b.longitude)
        if d is not None and d <= radius_km:
            serialized = BusinessSerializer(b).data
            serialized['distance_from_query_km'] = d
            businesses.append(serialized)
    businesses.sort(key=lambda x: x['distance_from_query_km'])

    bus_stops = BusStopSerializer(BusStop.objects.all(), many=True).data
    canteens = CanteenSerializer(Canteen.objects.filter(is_active=True), many=True).data
    facilities = CampusFacilitySerializer(CampusFacility.objects.all(), many=True).data
    today = timezone.now().date()
    offers = OfferSerializer(Offer.objects.filter(is_active=True, end_date__gte=today), many=True).data

    return Response({
        'campus': {
            'name': 'CUCEK – Cochin University College of Engineering Kuttanad',
            'address': 'Pulincunnu P.O., Kuttanad, Alappuzha, Kerala 688504',
            'latitude': CUCEK_LAT,
            'longitude': CUCEK_LNG,
            'discovery_radius_km': radius_km,
        },
        'transit_feed_status': {
            'is_live': False,
            'notice': 'Live bus/ferry GPS feed is not connected. Showing static Pulincunnu schedules with last-updated timestamps.',
        },
        'businesses': businesses,
        'facilities': facilities,
        'bus_stops': bus_stops,
        'canteens': canteens,
        'offers': offers,
    })
