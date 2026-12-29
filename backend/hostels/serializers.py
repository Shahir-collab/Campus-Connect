from rest_framework import serializers
from .models import (
    Hostel, HostelBooking, HostelEnquiry,
    HostelMaintenanceRequest, HostelReview, RoommateProfile,
)


class HostelSerializer(serializers.ModelSerializer):
    average_rating = serializers.ReadOnlyField()
    review_count = serializers.ReadOnlyField()
    owner_username = serializers.CharField(source='owner.username', read_only=True, default='CUCEK Directory')

    class Meta:
        model = Hostel
        fields = [
            'id', 'owner', 'owner_username', 'name', 'description', 'address', 'area',
            'hostel_type', 'room_type', 'price_per_month', 'total_rooms', 'available_rooms',
            'amenities', 'rules', 'images', 'contact_phone', 'contact_email',
            'latitude', 'longitude', 'distance_km', 'is_verified', 'is_active',
            'source', 'last_updated', 'created_at', 'average_rating', 'review_count',
        ]
        read_only_fields = ['owner', 'is_verified', 'distance_km', 'last_updated', 'created_at']


class HostelBookingSerializer(serializers.ModelSerializer):
    hostel_name = serializers.CharField(source='hostel.name', read_only=True)
    student_username = serializers.CharField(source='user.username', read_only=True)

    class Meta:
        model = HostelBooking
        fields = '__all__'
        read_only_fields = ['user', 'booking_date', 'expires_at', 'reservation_fee', 'cancellation_policy']


class HostelEnquirySerializer(serializers.ModelSerializer):
    hostel_name = serializers.CharField(source='hostel.name', read_only=True)
    student_username = serializers.CharField(source='student.username', read_only=True)

    class Meta:
        model = HostelEnquiry
        fields = [
            'id', 'student', 'student_username', 'hostel', 'hostel_name',
            'message', 'preferred_room_type', 'move_in_month', 'status',
            'owner_reply', 'replied_at', 'created_at',
        ]
        read_only_fields = ['student', 'hostel', 'status', 'owner_reply', 'replied_at', 'created_at']


class HostelReviewSerializer(serializers.ModelSerializer):
    user_name = serializers.CharField(source='user.username', read_only=True)

    class Meta:
        model = HostelReview
        fields = [
            'id', 'user', 'user_name', 'hostel', 'rating', 'comment',
            'owner_reply', 'owner_replied_at', 'moderation_status', 'created_at',
        ]
        read_only_fields = ['user', 'hostel', 'owner_reply', 'owner_replied_at', 'moderation_status', 'created_at']


class HostelMaintenanceRequestSerializer(serializers.ModelSerializer):
    hostel_name = serializers.CharField(source='hostel.name', read_only=True)
    resident_username = serializers.CharField(source='resident.username', read_only=True)

    class Meta:
        model = HostelMaintenanceRequest
        fields = '__all__'
        read_only_fields = ['resident', 'status', 'owner_note', 'created_at', 'updated_at']


class RoommateProfileSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source='user.username', read_only=True)
    department = serializers.CharField(source='user.department', read_only=True)
    semester = serializers.CharField(source='user.semester', read_only=True)

    class Meta:
        model = RoommateProfile
        fields = [
            'id', 'user', 'username', 'department', 'semester',
            'preferred_hostel_type', 'budget_max', 'preferred_area',
            'study_habits', 'bio', 'consent_visible', 'is_active', 'updated_at',
        ]
        read_only_fields = ['user', 'updated_at']
