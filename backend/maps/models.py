from django.contrib.auth import get_user_model
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from campus_connect.utils import CUCEK_LAT, CUCEK_LNG, haversine_km

User = get_user_model()


class Business(models.Model):
    """Local places, businesses, and services within ~5km of CUCEK (FR-20 to FR-24, FR-57)."""

    BUSINESS_CATEGORIES = (
        ('food', 'Food & Mess'),
        ('cafe', 'Cafe & Bakery'),
        ('stationery', 'Stationery & Print'),
        ('groceries', 'Groceries & Daily Needs'),
        ('transport', 'Transport & Ferry'),
        ('health', 'Health & Pharmacy'),
        ('recreation', 'Recreation & Attractions'),
        ('other', 'Other'),
    )

    owner = models.ForeignKey(User, related_name='owned_places', on_delete=models.SET_NULL, null=True, blank=True)
    name = models.CharField(max_length=200)
    category = models.CharField(max_length=20, choices=BUSINESS_CATEGORIES)
    description = models.TextField(blank=True)
    address = models.TextField()
    latitude = models.DecimalField(max_digits=9, decimal_places=6)
    longitude = models.DecimalField(max_digits=9, decimal_places=6)
    phone = models.CharField(max_length=20, blank=True)
    email = models.EmailField(blank=True)
    website = models.URLField(blank=True)
    opening_hours = models.JSONField(default=dict)
    images = models.JSONField(default=list)
    rating = models.DecimalField(max_digits=3, decimal_places=2, null=True, blank=True)
    is_verified = models.BooleanField(default=False)
    is_popular = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    source = models.CharField(max_length=150, default='CUCEK Local Discovery Directory')
    last_updated = models.DateTimeField(auto_now=True)
    view_count = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    @property
    def distance_km(self):
        return haversine_km(CUCEK_LAT, CUCEK_LNG, self.latitude, self.longitude)

    @property
    def review_count(self):
        return self.reviews.filter(moderation_status='approved').count()

    @property
    def average_rating(self):
        approved = self.reviews.filter(moderation_status='approved')
        if approved.exists():
            return round(sum(r.rating for r in approved) / approved.count(), 2)
        return float(self.rating) if self.rating is not None else None

    def __str__(self):
        return f'{self.name} ({self.category})'


class PlaceReview(models.Model):
    MODERATION_STATUSES = (
        ('approved', 'Approved'),
        ('hidden', 'Hidden'),
        ('removed', 'Removed'),
    )

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    business = models.ForeignKey(Business, related_name='reviews', on_delete=models.CASCADE)
    rating = models.IntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    comment = models.TextField()
    moderation_status = models.CharField(max_length=20, choices=MODERATION_STATUSES, default='approved')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ['user', 'business']
        ordering = ['-created_at']


class Offer(models.Model):
    """Student-friendly offers published by verified businesses or admins (FR-24, FR-58)."""

    business = models.ForeignKey(Business, related_name='offers', on_delete=models.CASCADE)
    title = models.CharField(max_length=150)
    description = models.TextField()
    terms = models.TextField(blank=True)
    discount_badge = models.CharField(max_length=50, default='Student Offer')
    start_date = models.DateField()
    end_date = models.DateField()
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)


class CampusFacility(models.Model):
    """On-campus CUCEK facilities for campus map & legend (FR-27)."""

    FACILITY_TYPES = (
        ('academic', 'Academic Block'),
        ('lab', 'Engineering Lab'),
        ('library', 'Library & Study'),
        ('canteen', 'Canteen & Dining'),
        ('emergency', 'First Aid & Security'),
        ('sports', 'Sports & Ground'),
        ('gate', 'Gate & Transit Point'),
    )

    name = models.CharField(max_length=150)
    facility_type = models.CharField(max_length=20, choices=FACILITY_TYPES)
    building = models.CharField(max_length=100, default='CUCEK Main Complex')
    floor = models.CharField(max_length=50, default='Ground Floor')
    description = models.TextField(blank=True)
    hours = models.CharField(max_length=100, default='8:30 AM – 5:30 PM')
    latitude = models.DecimalField(max_digits=9, decimal_places=6)
    longitude = models.DecimalField(max_digits=9, decimal_places=6)
    map_x = models.FloatField(default=50.0)  # Percentage coordinate on campus blueprint
    map_y = models.FloatField(default=50.0)


class BusStop(models.Model):
    """Pulincunnu bus stops and boat jetties with static schedules (FR-26)."""

    name = models.CharField(max_length=200)
    mode = models.CharField(max_length=20, default='bus')  # bus or ferry
    latitude = models.DecimalField(max_digits=9, decimal_places=6)
    longitude = models.DecimalField(max_digits=9, decimal_places=6)
    routes = models.JSONField(default=list)
    source = models.CharField(max_length=150, default='Pulincunnu Static Transit Timetable')
    is_live = models.BooleanField(default=False)
    last_updated = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name


class BusSchedule(models.Model):
    bus_stop = models.ForeignKey(BusStop, related_name='schedules', on_delete=models.CASCADE)
    route_number = models.CharField(max_length=20)
    destination = models.CharField(max_length=200)
    arrival_times = models.JSONField(default=list)
    is_live = models.BooleanField(default=False)
    source = models.CharField(max_length=150, default='Static Timetable (Not Live GPS)')
    last_updated = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)


class Canteen(models.Model):
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    latitude = models.DecimalField(max_digits=9, decimal_places=6)
    longitude = models.DecimalField(max_digits=9, decimal_places=6)
    opening_hours = models.JSONField(default=dict)
    contact_phone = models.CharField(max_length=20, blank=True)
    is_active = models.BooleanField(default=True)
    last_updated = models.DateTimeField(auto_now=True)


class MenuItem(models.Model):
    canteen = models.ForeignKey(Canteen, related_name='menu_items', on_delete=models.CASCADE)
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=6, decimal_places=2)
    category = models.CharField(max_length=50)
    is_veg = models.BooleanField(default=True)
    is_available = models.BooleanField(default=True)
