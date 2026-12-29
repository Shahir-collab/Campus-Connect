from rest_framework import serializers
from .models import RecommendationFeedback, UserPreference


class UserPreferenceSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserPreference
        fields = [
            'id', 'preferred_price_range_min', 'preferred_price_range_max',
            'max_distance_km', 'preferred_room_type', 'preferred_amenities',
            'preferred_categories', 'preferred_place_categories',
            'budget_conscious', 'updated_at',
        ]
        read_only_fields = ['id', 'updated_at']


class RecommendationFeedbackSerializer(serializers.ModelSerializer):
    class Meta:
        model = RecommendationFeedback
        fields = ['id', 'item_type', 'item_id', 'feedback_type', 'ranking_mode', 'created_at']
        read_only_fields = ['id', 'created_at']
