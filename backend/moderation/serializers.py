from rest_framework import serializers
from .models import Appeal, AuditLog, PlatformSetting, Report


class PlatformSettingSerializer(serializers.ModelSerializer):
    class Meta:
        model = PlatformSetting
        fields = [
            'booking_deposit_amount', 'cancellation_policy',
            'prohibited_items_policy', 'listing_expiry_days', 'updated_at',
        ]


class ReportSerializer(serializers.ModelSerializer):
    reporter_username = serializers.CharField(source='reporter.username', read_only=True)
    reviewed_by_username = serializers.CharField(source='reviewed_by.username', read_only=True, default='')

    class Meta:
        model = Report
        fields = [
            'id', 'reporter', 'reporter_username', 'target_type', 'target_id',
            'reason', 'details', 'status', 'resolution_note',
            'reviewed_by', 'reviewed_by_username', 'created_at', 'updated_at',
        ]
        read_only_fields = ['reporter', 'status', 'resolution_note', 'reviewed_by', 'created_at', 'updated_at']


class AppealSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source='user.username', read_only=True)

    class Meta:
        model = Appeal
        fields = [
            'id', 'user', 'username', 'appeal_type', 'target_type', 'target_id',
            'reason', 'status', 'admin_response', 'created_at', 'updated_at',
        ]
        read_only_fields = ['user', 'status', 'admin_response', 'created_at', 'updated_at']


class AuditLogSerializer(serializers.ModelSerializer):
    actor_username = serializers.CharField(source='actor.username', read_only=True, default='system')

    class Meta:
        model = AuditLog
        fields = ['id', 'actor', 'actor_username', 'action', 'target_type', 'target_id', 'details', 'created_at']
