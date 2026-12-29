from django.contrib.auth import get_user_model
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from campus_connect.utils import CUCEK_LAT, CUCEK_LNG, haversine_km

User = get_user_model()


class Hostel(models.Model):
    HOSTEL_TYPES = (
        ('ladies', 'Ladies Hostel'),
        ('mens', 'Mens Hostel'),
        ('mixed', 'Co-ed / PG'),
    )
    ROOM_TYPES = (
        ('single', 'Single Room'),
        ('shared', 'Shared Room (2-3 Bed)'),
        ('dorm', 'Dormitory'),
        ('mixed', 'Single & Shared'),
    )

    owner = models.ForeignKey(User, related_name='owned_hostels', on_delete=models.SET_NULL, null=True, blank=True)
    name = models.CharField(max_length=200)
    description = models.TextField()
    address = models.TextField()
    area = models.CharField(max_length=120, default='Pulincunnu')
    hostel_type = models.CharField(max_length=20, choices=HOSTEL_TYPES, default='mens')
    room_type = models.CharField(max_length=20, choices=ROOM_TYPES, default='shared')
    price_per_month = models.DecimalField(max_digits=10, decimal_places=2)
    total_rooms = models.PositiveIntegerField()
    available_rooms = models.PositiveIntegerField()
    amenities = models.JSONField(default=list)
    rules = models.JSONField(default=list)
    images = models.JSONField(default=list)
    contact_phone = models.CharField(max_length=20)
    contact_email = models.EmailField()
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    distance_km = models.DecimalField(max_digits=5, decimal_places=2, default=0.50)
    is_verified = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    source = models.CharField(max_length=120, default='CUCEK Student & Owner Directory')
    last_updated = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if self.latitude is not None and self.longitude is not None:
            computed = haversine_km(CUCEK_LAT, CUCEK_LNG, self.latitude, self.longitude)
            if computed is not None:
                self.distance_km = computed
        super().save(*args, **kwargs)

    @property
    def review_count(self):
        return self.reviews.filter(moderation_status='approved').count()

    @property
    def average_rating(self):
        approved = self.reviews.filter(moderation_status='approved')
        if not approved.exists():
            return None
        return round(sum(r.rating for r in approved) / approved.count(), 2)

    def __str__(self):
        return self.name


class HostelBooking(models.Model):
    BOOKING_STATUS = (
        ('pending', 'Pending Hold'),
        ('confirmed', 'Confirmed'),
        ('cancelled', 'Cancelled'),
        ('expired', 'Expired'),
    )

    user = models.ForeignKey(User, related_name='hostel_bookings', on_delete=models.CASCADE)
    hostel = models.ForeignKey(Hostel, related_name='bookings', on_delete=models.CASCADE)
    booking_date = models.DateTimeField(auto_now_add=True)
    check_in_date = models.DateField()
    duration_months = models.PositiveIntegerField(default=1)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    reservation_fee = models.DecimalField(max_digits=8, decimal_places=2, default=500)
    cancellation_policy = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=BOOKING_STATUS, default='pending')
    expires_at = models.DateTimeField()

    def __str__(self):
        return f'{self.user.username} - {self.hostel.name} ({self.status})'


class HostelEnquiry(models.Model):
    ENQUIRY_STATUS = (
        ('pending', 'Pending'),
        ('replied', 'Replied'),
        ('accepted', 'Accepted'),
        ('declined', 'Declined'),
    )

    student = models.ForeignKey(User, related_name='hostel_enquiries', on_delete=models.CASCADE)
    hostel = models.ForeignKey(Hostel, related_name='enquiries', on_delete=models.CASCADE)
    message = models.TextField()
    preferred_room_type = models.CharField(max_length=30, default='shared')
    move_in_month = models.CharField(max_length=40, blank=True)
    status = models.CharField(max_length=20, choices=ENQUIRY_STATUS, default='pending')
    owner_reply = models.TextField(blank=True)
    replied_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']


class HostelReview(models.Model):
    MODERATION_STATUSES = (
        ('approved', 'Approved'),
        ('hidden', 'Hidden'),
        ('removed', 'Removed'),
    )

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    hostel = models.ForeignKey(Hostel, related_name='reviews', on_delete=models.CASCADE)
    rating = models.IntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    comment = models.TextField()
    owner_reply = models.TextField(blank=True)
    owner_replied_at = models.DateTimeField(null=True, blank=True)
    moderation_status = models.CharField(max_length=20, choices=MODERATION_STATUSES, default='approved')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ['user', 'hostel']
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.user.username} - {self.hostel.name} ({self.rating}★)'


class HostelMaintenanceRequest(models.Model):
    STATUS_CHOICES = (
        ('open', 'Open'),
        ('in_progress', 'In Progress'),
        ('resolved', 'Resolved'),
    )

    resident = models.ForeignKey(User, related_name='maintenance_requests', on_delete=models.CASCADE)
    hostel = models.ForeignKey(Hostel, related_name='maintenance_requests', on_delete=models.CASCADE)
    room_number = models.CharField(max_length=20)
    category = models.CharField(max_length=40, default='General')
    description = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='open')
    owner_note = models.TextField(blank=True)
    consent_shared_with_warden = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']


class RoommateProfile(models.Model):
    user = models.OneToOneField(User, related_name='roommate_profile', on_delete=models.CASCADE)
    preferred_hostel_type = models.CharField(max_length=20, default='mens')
    budget_max = models.DecimalField(max_digits=8, decimal_places=2, default=6500)
    preferred_area = models.CharField(max_length=100, default='Pulincunnu')
    study_habits = models.CharField(max_length=120, blank=True)
    bio = models.TextField(blank=True)
    consent_visible = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)
