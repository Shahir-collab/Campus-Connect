from django.utils import timezone
from rest_framework import serializers
from .models import BusSchedule, BusStop, Business, CampusFacility, Canteen, MenuItem, Offer, PlaceReview


class OfferSerializer(serializers.ModelSerializer):
    business_name = serializers.CharField(source='business.name', read_only=True)

    class Meta:
        model = Offer
        fields = [
            'id', 'business', 'business_name', 'title', 'description',
            'terms', 'discount_badge', 'start_date', 'end_date', 'is_active', 'created_at',
        ]
        read_only_fields = ['created_at']


class PlaceReviewSerializer(serializers.ModelSerializer):
    user_name = serializers.CharField(source='user.username', read_only=True)

    class Meta:
        model = PlaceReview
        fields = ['id', 'user', 'user_name', 'business', 'rating', 'comment', 'moderation_status', 'created_at']
        read_only_fields = ['user', 'business', 'moderation_status', 'created_at']


class BusinessSerializer(serializers.ModelSerializer):
    distance_km = serializers.ReadOnlyField()
    average_rating = serializers.ReadOnlyField()
    review_count = serializers.ReadOnlyField()
    owner_username = serializers.CharField(source='owner.username', read_only=True, default='CUCEK Directory')
    active_offers = serializers.SerializerMethodField()

    class Meta:
        model = Business
        fields = [
            'id', 'owner', 'owner_username', 'name', 'category', 'description',
            'address', 'latitude', 'longitude', 'distance_km', 'phone', 'email', 'website',
            'opening_hours', 'images', 'average_rating', 'review_count',
            'is_verified', 'is_popular', 'is_active', 'source', 'last_updated',
            'active_offers', 'created_at',
        ]
        read_only_fields = ['owner', 'is_verified', 'last_updated', 'created_at']

    def get_active_offers(self, obj):
        today = timezone.now().date()
        offers = obj.offers.filter(is_active=True, start_date__lte=today, end_date__gte=today)
        return OfferSerializer(offers, many=True).data


class CampusFacilitySerializer(serializers.ModelSerializer):
    class Meta:
        model = CampusFacility
        fields = '__all__'


class BusScheduleSerializer(serializers.ModelSerializer):
    class Meta:
        model = BusSchedule
        fields = '__all__'


class BusStopSerializer(serializers.ModelSerializer):
    schedules = BusScheduleSerializer(many=True, read_only=True)

    class Meta:
        model = BusStop
        fields = '__all__'


class MenuItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = MenuItem
        fields = '__all__'
        read_only_fields = ['canteen']


class CanteenSerializer(serializers.ModelSerializer):
    menu_items = MenuItemSerializer(many=True, read_only=True)

    class Meta:
        model = Canteen
        fields = '__all__'
