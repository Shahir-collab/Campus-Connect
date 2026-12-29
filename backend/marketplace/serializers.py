from rest_framework import serializers
from .models import MarketplaceInterest, MarketplaceItem, MeetupSpot


class MeetupSpotSerializer(serializers.ModelSerializer):
    class Meta:
        model = MeetupSpot
        fields = ['id', 'name', 'description', 'landmark', 'safety_note', 'is_active']


class MarketplaceItemSerializer(serializers.ModelSerializer):
    seller_name = serializers.CharField(source='seller.username', read_only=True)
    meetup_spot_detail = MeetupSpotSerializer(source='meetup_spot', read_only=True)
    contact_details = serializers.SerializerMethodField()

    class Meta:
        model = MarketplaceItem
        fields = [
            'id', 'seller', 'seller_name', 'title', 'description', 'category',
            'listing_type', 'price', 'images', 'condition', 'status', 'location',
            'meetup_spot', 'meetup_spot_detail', 'availability_start', 'availability_end',
            'return_terms', 'contact_preference', 'show_contact_publicly',
            'contact_details', 'is_negotiable', 'moderation_reason',
            'expires_at', 'created_at', 'updated_at',
        ]
        read_only_fields = ['seller', 'moderation_reason', 'expires_at', 'created_at', 'updated_at']

    def get_contact_details(self, obj):
        request = self.context.get('request')
        user = getattr(request, 'user', None)
        is_seller = bool(user and user.is_authenticated and obj.seller_id == user.id)
        if obj.show_contact_publicly or is_seller:
            return {'phone': obj.seller.phone, 'email': obj.seller.email}
        return None


class MarketplaceInterestSerializer(serializers.ModelSerializer):
    buyer_name = serializers.CharField(source='buyer.username', read_only=True)
    item_title = serializers.CharField(source='item.title', read_only=True)

    class Meta:
        model = MarketplaceInterest
        fields = [
            'id', 'buyer', 'buyer_name', 'item', 'item_title', 'message',
            'offered_price', 'seller_reply', 'status', 'created_at', 'updated_at',
        ]
        read_only_fields = ['buyer', 'item', 'seller_reply', 'status', 'created_at', 'updated_at']
