from datetime import timedelta
from django.contrib.auth import get_user_model
from django.db import models
from django.utils import timezone

User = get_user_model()


def default_listing_expiry():
    return timezone.now() + timedelta(days=60)


class MeetupSpot(models.Model):
    """Administrator-approved safe campus exchange spots at CUCEK (FR-69)."""

    name = models.CharField(max_length=150)
    description = models.TextField()
    landmark = models.CharField(max_length=150)
    safety_note = models.CharField(max_length=255, default='Public daytime campus spot with security nearby.')
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.name


class MarketplaceItem(models.Model):
    ITEM_STATUS = (
        ('available', 'Available'),
        ('reserved', 'Reserved'),
        ('sold', 'Sold'),
        ('unavailable', 'Unavailable'),
        ('removed', 'Removed by Moderator'),
        ('expired', 'Expired'),
    )
    LISTING_TYPES = (
        ('sale', 'For Sale'),
        ('rent', 'For Rent'),
        ('lend', 'Lending'),
        ('exchange', 'Exchange / Swap'),
    )
    CATEGORIES = (
        ('books', 'Books & Notes'),
        ('electronics', 'Electronics & Calculators'),
        ('stationary', 'Stationery & Drawing'),
        ('vehicles', 'Bicycles & Commute'),
        ('furniture', 'Hostel & Room Gear'),
        ('clothing', 'Clothing & Lab Coats'),
        ('sports', 'Sports & Fitness'),
        ('other', 'Other'),
    )

    seller = models.ForeignKey(User, related_name='marketplace_items', on_delete=models.CASCADE)
    title = models.CharField(max_length=200)
    description = models.TextField()
    category = models.CharField(max_length=20, choices=CATEGORIES)
    listing_type = models.CharField(max_length=20, choices=LISTING_TYPES, default='sale')
    price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    images = models.JSONField(default=list)
    condition = models.CharField(max_length=50, default='Good')
    status = models.CharField(max_length=20, choices=ITEM_STATUS, default='available')
    location = models.CharField(max_length=200, default='CUCEK Pulincunnu')
    meetup_spot = models.ForeignKey(MeetupSpot, null=True, blank=True, on_delete=models.SET_NULL)
    availability_start = models.DateField(null=True, blank=True)
    availability_end = models.DateField(null=True, blank=True)
    return_terms = models.CharField(max_length=255, blank=True)
    contact_preference = models.CharField(max_length=50, default='In-App Enquiry')
    show_contact_publicly = models.BooleanField(default=False)
    is_negotiable = models.BooleanField(default=True)
    moderation_reason = models.TextField(blank=True)
    expires_at = models.DateTimeField(default=default_listing_expiry)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.title} - INR {self.price}'


class MarketplaceInterest(models.Model):
    STATUS_CHOICES = (
        ('sent', 'Sent'),
        ('replied', 'Replied'),
        ('accepted', 'Accepted'),
        ('declined', 'Declined'),
    )

    buyer = models.ForeignKey(User, related_name='marketplace_enquiries', on_delete=models.CASCADE)
    item = models.ForeignKey(MarketplaceItem, related_name='interests', on_delete=models.CASCADE)
    message = models.TextField(blank=True)
    offered_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    seller_reply = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='sent')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ['buyer', 'item']
        ordering = ['-created_at']
