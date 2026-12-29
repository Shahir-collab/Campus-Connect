from rest_framework import serializers
from .models import (
    DirectMessage, ForumComment, ForumPost, LostFoundClaim,
    LostFoundItem, Notification, RideParticipant, SavedItem,
    SavedSearch, SharedRide,
)


class SavedItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = SavedItem
        fields = ['id', 'item_type', 'item_id', 'created_at']
        read_only_fields = ['id', 'created_at']


class SavedSearchSerializer(serializers.ModelSerializer):
    class Meta:
        model = SavedSearch
        fields = ['id', 'name', 'target_type', 'query', 'filters', 'notify_on_match', 'last_matched_count', 'created_at']
        read_only_fields = ['id', 'last_matched_count', 'created_at']


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = ['id', 'notif_type', 'title', 'message', 'link', 'is_read', 'read_at', 'created_at']
        read_only_fields = ['id', 'created_at']


class ForumCommentSerializer(serializers.ModelSerializer):
    author_username = serializers.CharField(source='author.username', read_only=True)

    class Meta:
        model = ForumComment
        fields = ['id', 'post', 'author', 'author_username', 'body', 'created_at']
        read_only_fields = ['id', 'post', 'author', 'created_at']


class ForumPostSerializer(serializers.ModelSerializer):
    author_username = serializers.CharField(source='author.username', read_only=True)
    comments = ForumCommentSerializer(many=True, read_only=True)
    comment_count = serializers.SerializerMethodField()

    class Meta:
        model = ForumPost
        fields = ['id', 'author', 'author_username', 'topic', 'title', 'body', 'upvotes', 'comment_count', 'comments', 'created_at']
        read_only_fields = ['id', 'author', 'upvotes', 'created_at']

    def get_comment_count(self, obj):
        return obj.comments.filter(is_active=True).count()


class DirectMessageSerializer(serializers.ModelSerializer):
    sender_username = serializers.CharField(source='sender.username', read_only=True)
    recipient_username = serializers.CharField(source='recipient.username', read_only=True)

    class Meta:
        model = DirectMessage
        fields = [
            'id', 'sender', 'sender_username', 'recipient', 'recipient_username',
            'subject', 'body', 'context_type', 'context_id', 'is_read', 'created_at',
        ]
        read_only_fields = ['id', 'sender', 'is_read', 'created_at']


class LostFoundClaimSerializer(serializers.ModelSerializer):
    claimant_username = serializers.CharField(source='claimant.username', read_only=True)

    class Meta:
        model = LostFoundClaim
        fields = ['id', 'item', 'claimant', 'claimant_username', 'verification_detail', 'status', 'created_at']
        read_only_fields = ['id', 'item', 'claimant', 'status', 'created_at']


class LostFoundItemSerializer(serializers.ModelSerializer):
    poster_username = serializers.CharField(source='poster.username', read_only=True)
    contact_note = serializers.SerializerMethodField()
    claims_count = serializers.SerializerMethodField()

    class Meta:
        model = LostFoundItem
        fields = [
            'id', 'poster', 'poster_username', 'mode', 'title', 'description',
            'location', 'item_date', 'contact_note', 'status', 'claims_count', 'created_at',
        ]
        read_only_fields = ['id', 'poster', 'status', 'created_at']

    def get_contact_note(self, obj):
        request = self.context.get('request')
        user = getattr(request, 'user', None)
        if not user or not user.is_authenticated:
            return None
        # Only reveal contact details to poster or an accepted claimant (FR-68)
        if obj.poster_id == user.id:
            return obj.contact_note
        if obj.claims.filter(claimant=user, status='accepted').exists():
            return obj.contact_note
        return None

    def get_claims_count(self, obj):
        return obj.claims.count()


class SharedRideSerializer(serializers.ModelSerializer):
    poster_username = serializers.CharField(source='poster.username', read_only=True)
    seats_remaining = serializers.SerializerMethodField()
    has_joined = serializers.SerializerMethodField()

    class Meta:
        model = SharedRide
        fields = [
            'id', 'poster', 'poster_username', 'origin', 'destination',
            'departure_time', 'seats_total', 'seats_remaining', 'vehicle_note',
            'safety_consent_ack', 'has_joined', 'is_active', 'created_at',
        ]
        read_only_fields = ['id', 'poster', 'is_active', 'created_at']

    def get_seats_remaining(self, obj):
        return max(0, obj.seats_total - obj.participants.count())

    def get_has_joined(self, obj):
        request = self.context.get('request')
        user = getattr(request, 'user', None)
        if not user or not user.is_authenticated:
            return False
        return obj.participants.filter(student=user).exists()
