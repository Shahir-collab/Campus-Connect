from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone


def default_notification_preferences():
    return {
        'in_app': True,
        'email': True,
        'sms': False,
        'booking_updates': True,
        'event_reminders': True,
        'saved_searches': True,
    }


class CustomUser(AbstractUser):
    """Platform user supporting student, partner, and administrator roles."""

    USER_TYPES = (
        ('student', 'Student'),
        ('hostel_owner', 'Hostel Owner / Manager'),
        ('business_owner', 'Local Business / Vendor'),
        ('event_organizer', 'Event Organizer'),
        ('admin', 'Administrator'),
        ('business', 'Business Owner (Legacy)'),
    )

    VERIFICATION_STATUSES = (
        ('unverified', 'Unverified'),
        ('pending', 'Pending Review'),
        ('verified', 'Verified'),
        ('rejected', 'Rejected'),
    )

    AUTH_PROVIDERS = (
        ('email', 'Email & Password'),
        ('google', 'Google / Gmail'),
    )

    email = models.EmailField(unique=True)
    user_type = models.CharField(max_length=20, choices=USER_TYPES, default='student')
    auth_provider = models.CharField(max_length=20, choices=AUTH_PROVIDERS, default='email')
    google_sub = models.CharField(max_length=128, blank=True, null=True)
    phone = models.CharField(max_length=20, blank=True)
    college_id = models.CharField(max_length=32, blank=True)
    department = models.CharField(max_length=80, blank=True)
    semester = models.CharField(max_length=20, blank=True)
    bio = models.TextField(blank=True)
    profile_image = models.ImageField(upload_to='profiles/', blank=True, null=True)
    avatar_url = models.URLField(blank=True)

    is_student_verified = models.BooleanField(default=False)
    is_partner_verified = models.BooleanField(default=False)
    verification_status = models.CharField(max_length=20, choices=VERIFICATION_STATUSES, default='unverified')
    verification_notes = models.TextField(blank=True)

    is_suspended = models.BooleanField(default=False)
    suspension_reason = models.TextField(blank=True)
    is_deleted = models.BooleanField(default=False)
    deleted_at = models.DateTimeField(null=True, blank=True)

    token_version = models.PositiveIntegerField(default=1)
    notification_preferences = models.JSONField(default=default_notification_preferences)
    personalization_opt_out = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    @property
    def is_partner_role(self):
        return self.user_type in ('hostel_owner', 'business_owner', 'business', 'event_organizer')

    def anonymize_and_delete(self):
        """Soft-delete and scrub PII per SRS FR-49 retention rules while keeping referential integrity."""
        stamp = int(timezone.now().timestamp())
        self.is_active = False
        self.is_deleted = True
        self.deleted_at = timezone.now()
        self.token_version += 1
        self.username = f'deleted_user_{self.id}_{stamp}'
        self.email = f'deleted_{self.id}_{stamp}@deleted.local'
        self.first_name = 'Deleted'
        self.last_name = 'User'
        self.phone = ''
        self.college_id = ''
        self.department = ''
        self.semester = ''
        self.bio = ''
        self.avatar_url = ''
        self.google_sub = None
        self.set_unusable_password()
        self.save()

    def __str__(self):
        return f'{self.username} ({self.user_type})'


class LoginThrottle(models.Model):
    """Tracks repeated failed sign-in attempts per identifier for lockout enforcement (FR-50)."""

    identifier = models.CharField(max_length=150, unique=True)
    failed_attempts = models.PositiveIntegerField(default=0)
    last_failed_at = models.DateTimeField(null=True, blank=True)
    locked_until = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f'{self.identifier} ({self.failed_attempts} failed)'


class PasswordResetToken(models.Model):
    """One-time password recovery token (FR-01)."""

    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='reset_tokens')
    token = models.CharField(max_length=64, unique=True)
    expires_at = models.DateTimeField()
    used = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def is_valid(self):
        return not self.used and self.expires_at > timezone.now()
