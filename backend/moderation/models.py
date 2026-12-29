from django.contrib.auth import get_user_model
from django.db import models

User = get_user_model()


DEFAULT_PROHIBITED_POLICY = (
    'Campus Deals prohibits listing alcohol, tobacco, vapes, controlled substances, weapons, '
    'prescription medications, stolen goods, leaked exam papers, counterfeit IDs, hazardous chemicals, '
    'or any illegal/unsafe items. Moderators may remove violating listings and suspend repeat offenders.'
)

DEFAULT_CANCELLATION_POLICY = (
    'Temporary room holds expire automatically after 30 minutes if not confirmed. Confirmed holds are '
    'subject to hostel manager review; cancellations within 24 hours receive full deposit adjustment per '
    'the hostel partner agreement.'
)


class PlatformSetting(models.Model):
    """Singleton platform configuration for deposits and policies (FR-12, FR-63)."""

    booking_deposit_amount = models.DecimalField(max_digits=8, decimal_places=2, default=500.00)
    cancellation_policy = models.TextField(default=DEFAULT_CANCELLATION_POLICY)
    prohibited_items_policy = models.TextField(default=DEFAULT_PROHIBITED_POLICY)
    listing_expiry_days = models.PositiveIntegerField(default=60)
    updated_at = models.DateTimeField(auto_now=True)

    @classmethod
    def get_solo(cls):
        obj, _ = cls.objects.get_or_create(id=1)
        return obj


class Report(models.Model):
    TARGET_TYPES = (
        ('hostel', 'Hostel'),
        ('marketplace', 'Marketplace Listing'),
        ('place', 'Local Place'),
        ('event', 'Event'),
        ('hostel_review', 'Hostel Review'),
        ('place_review', 'Place Review'),
        ('forum_post', 'Forum Post'),
        ('message', 'Direct Message'),
        ('ride', 'Shared Ride'),
        ('user', 'User Account'),
    )
    STATUS_CHOICES = (
        ('open', 'Open'),
        ('reviewing', 'Under Review'),
        ('resolved', 'Resolved'),
        ('dismissed', 'Dismissed'),
    )

    reporter = models.ForeignKey(User, related_name='filed_reports', on_delete=models.CASCADE)
    target_type = models.CharField(max_length=30, choices=TARGET_TYPES)
    target_id = models.PositiveIntegerField()
    reason = models.CharField(max_length=150)
    details = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='open')
    resolution_note = models.TextField(blank=True)
    reviewed_by = models.ForeignKey(
        User, related_name='reviewed_reports', on_delete=models.SET_NULL, null=True, blank=True
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']


class Appeal(models.Model):
    APPEAL_TYPES = (
        ('content_removal', 'Content Removal Appeal'),
        ('suspension', 'Account Suspension Appeal'),
    )
    STATUS_CHOICES = (
        ('pending', 'Pending Review'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    )

    user = models.ForeignKey(User, related_name='appeals', on_delete=models.CASCADE)
    appeal_type = models.CharField(max_length=30, choices=APPEAL_TYPES)
    target_type = models.CharField(max_length=30, blank=True)
    target_id = models.PositiveIntegerField(null=True, blank=True)
    reason = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    admin_response = models.TextField(blank=True)
    reviewed_by = models.ForeignKey(
        User, related_name='reviewed_appeals', on_delete=models.SET_NULL, null=True, blank=True
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']


class AuditLog(models.Model):
    """Immutable audit log of administrator and moderator actions (FR-66)."""

    actor = models.ForeignKey(User, related_name='audit_actions', on_delete=models.SET_NULL, null=True)
    action = models.CharField(max_length=120)
    target_type = models.CharField(max_length=40)
    target_id = models.PositiveIntegerField(null=True, blank=True)
    details = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
