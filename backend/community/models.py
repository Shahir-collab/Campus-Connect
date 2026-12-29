from django.contrib.auth import get_user_model
from django.db import models

User = get_user_model()


class SavedItem(models.Model):
    ITEM_TYPES = (
        ('hostel', 'Hostel'),
        ('marketplace', 'Campus Deal'),
        ('place', 'Local Place'),
        ('event', 'Event'),
    )

    user = models.ForeignKey(User, related_name='saved_items', on_delete=models.CASCADE)
    item_type = models.CharField(max_length=20, choices=ITEM_TYPES)
    item_id = models.PositiveIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ['user', 'item_type', 'item_id']
        ordering = ['-created_at']


class SavedSearch(models.Model):
    user = models.ForeignKey(User, related_name='saved_searches', on_delete=models.CASCADE)
    name = models.CharField(max_length=120)
    target_type = models.CharField(max_length=20, default='all')
    query = models.CharField(max_length=200, blank=True)
    filters = models.JSONField(default=dict)
    notify_on_match = models.BooleanField(default=True)
    last_matched_count = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']


class Notification(models.Model):
    NOTIF_TYPES = (
        ('enquiry', 'Enquiry Update'),
        ('booking', 'Booking Update'),
        ('event', 'Event Reminder'),
        ('saved_search', 'Saved Search Match'),
        ('moderation', 'Moderation Update'),
        ('community', 'Community Update'),
        ('system', 'System'),
    )

    user = models.ForeignKey(User, related_name='notifications', on_delete=models.CASCADE)
    notif_type = models.CharField(max_length=20, choices=NOTIF_TYPES, default='system')
    title = models.CharField(max_length=160)
    message = models.TextField()
    link = models.CharField(max_length=200, blank=True)
    is_read = models.BooleanField(default=False)
    read_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']


class ForumPost(models.Model):
    TOPICS = (
        ('general', 'General Campus'),
        ('academics', 'Academics & Labs'),
        ('hostel_life', 'Hostel & Mess'),
        ('travel', 'Pulincunnu Travel & Ferry'),
        ('clubs', 'Clubs & Tech'),
    )

    author = models.ForeignKey(User, related_name='forum_posts', on_delete=models.CASCADE)
    topic = models.CharField(max_length=30, choices=TOPICS, default='general')
    title = models.CharField(max_length=200)
    body = models.TextField()
    upvotes = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']


class ForumComment(models.Model):
    post = models.ForeignKey(ForumPost, related_name='comments', on_delete=models.CASCADE)
    author = models.ForeignKey(User, on_delete=models.CASCADE)
    body = models.TextField()
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']


class UserBlock(models.Model):
    blocker = models.ForeignKey(User, related_name='blocked_users', on_delete=models.CASCADE)
    blocked = models.ForeignKey(User, related_name='blocked_by', on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ['blocker', 'blocked']


class DirectMessage(models.Model):
    sender = models.ForeignKey(User, related_name='sent_messages', on_delete=models.CASCADE)
    recipient = models.ForeignKey(User, related_name='received_messages', on_delete=models.CASCADE)
    subject = models.CharField(max_length=150, blank=True)
    body = models.TextField()
    context_type = models.CharField(max_length=30, blank=True)
    context_id = models.IntegerField(null=True, blank=True)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']


class LostFoundItem(models.Model):
    ITEM_MODES = (
        ('lost', 'Lost'),
        ('found', 'Found'),
    )
    STATUS_CHOICES = (
        ('open', 'Open'),
        ('claimed', 'Claim Accepted'),
        ('resolved', 'Returned / Closed'),
    )

    poster = models.ForeignKey(User, related_name='lost_found_posts', on_delete=models.CASCADE)
    mode = models.CharField(max_length=10, choices=ITEM_MODES, default='lost')
    title = models.CharField(max_length=160)
    description = models.TextField()
    location = models.CharField(max_length=160)
    item_date = models.DateField()
    contact_note = models.CharField(max_length=200)  # Strictly hidden until claim accepted (FR-68)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='open')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']


class LostFoundClaim(models.Model):
    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('accepted', 'Accepted'),
        ('rejected', 'Rejected'),
    )

    item = models.ForeignKey(LostFoundItem, related_name='claims', on_delete=models.CASCADE)
    claimant = models.ForeignKey(User, related_name='lost_found_claims', on_delete=models.CASCADE)
    verification_detail = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ['item', 'claimant']


class SharedRide(models.Model):
    """Student ride-sharing board without platform fare handling (FR-70)."""

    poster = models.ForeignKey(User, related_name='posted_rides', on_delete=models.CASCADE)
    origin = models.CharField(max_length=160, default='CUCEK Main Gate, Pulincunnu')
    destination = models.CharField(max_length=160)
    departure_time = models.DateTimeField()
    seats_total = models.PositiveIntegerField(default=3)
    vehicle_note = models.CharField(max_length=120, blank=True)
    safety_consent_ack = models.BooleanField(default=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['departure_time']


class RideParticipant(models.Model):
    ride = models.ForeignKey(SharedRide, related_name='participants', on_delete=models.CASCADE)
    student = models.ForeignKey(User, related_name='joined_rides', on_delete=models.CASCADE)
    note = models.CharField(max_length=160, blank=True)
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ['ride', 'student']
