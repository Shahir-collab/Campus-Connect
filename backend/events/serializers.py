from rest_framework import serializers
from .models import Club, ClubMembership, Event, EventRegistration, FacultyMember, Notice


class EventSerializer(serializers.ModelSerializer):
    organizer_name = serializers.CharField(source='organizer.username', read_only=True)
    participant_count = serializers.ReadOnlyField()
    is_registered = serializers.SerializerMethodField()

    class Meta:
        model = Event
        fields = [
            'id', 'title', 'description', 'event_type', 'organizer', 'organizer_name',
            'organizer_label', 'venue', 'venue_map_url', 'latitude', 'longitude',
            'start_date', 'end_date', 'max_participants', 'registration_fee',
            'registration_instructions', 'poster_url', 'contact_email', 'contact_phone',
            'status', 'is_active', 'participant_count', 'is_registered', 'created_at', 'updated_at',
        ]
        read_only_fields = ['organizer', 'created_at', 'updated_at']

    def get_is_registered(self, obj):
        request = self.context.get('request')
        user = getattr(request, 'user', None)
        if not user or not user.is_authenticated:
            return False
        return obj.registrations.filter(user=user, status='confirmed').exists()


class EventRegistrationSerializer(serializers.ModelSerializer):
    event_title = serializers.CharField(source='event.title', read_only=True)
    event_start = serializers.DateTimeField(source='event.start_date', read_only=True)
    event_venue = serializers.CharField(source='event.venue', read_only=True)
    user_name = serializers.CharField(source='user.username', read_only=True)

    class Meta:
        model = EventRegistration
        fields = ['id', 'user', 'user_name', 'event', 'event_title', 'event_start', 'event_venue', 'registration_date', 'status', 'note']
        read_only_fields = ['user', 'registration_date']


class NoticeSerializer(serializers.ModelSerializer):
    author_username = serializers.CharField(source='author.username', read_only=True, default='CUCEK')

    class Meta:
        model = Notice
        fields = ['id', 'title', 'content', 'category', 'author', 'author_username', 'source', 'is_pinned', 'is_active', 'published_at']
        read_only_fields = ['author', 'published_at']


class ClubSerializer(serializers.ModelSerializer):
    members_count = serializers.SerializerMethodField()
    is_member = serializers.SerializerMethodField()

    class Meta:
        model = Club
        fields = [
            'id', 'name', 'tagline', 'description', 'category', 'lead_contact',
            'meeting_schedule', 'is_recruiting', 'members_count', 'is_member', 'created_at',
        ]
        read_only_fields = ['created_at']

    def get_members_count(self, obj):
        return obj.memberships.count()

    def get_is_member(self, obj):
        request = self.context.get('request')
        user = getattr(request, 'user', None)
        if not user or not user.is_authenticated:
            return False
        return obj.memberships.filter(user=user).exists()


class FacultyMemberSerializer(serializers.ModelSerializer):
    class Meta:
        model = FacultyMember
        fields = ['id', 'profile_id', 'name', 'designation', 'department', 'bio', 'profile_url']
