from django.contrib.auth import get_user_model
from django.db import models

User = get_user_model()


class UserPreference(models.Model):
    """Stores opt-in ranking preferences without any sensitive personal attributes (FR-46, FR-47)."""

    user = models.OneToOneField(User, related_name='recommendation_preferences', on_delete=models.CASCADE)
    preferred_price_range_min = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    preferred_price_range_max = models.DecimalField(max_digits=10, decimal_places=2, default=12000)
    max_distance_km = models.DecimalField(max_digits=5, decimal_places=2, default=5.0)
    preferred_room_type = models.CharField(max_length=30, blank=True)
    preferred_amenities = models.JSONField(default=list)
    preferred_categories = models.JSONField(default=list)
    preferred_place_categories = models.JSONField(default=list)
    budget_conscious = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)


class UserInteraction(models.Model):
    INTERACTION_TYPES = (
        ('impression', 'Impression'),
        ('view', 'View'),
        ('click', 'Click'),
        ('like', 'Like'),
        ('save', 'Save'),
        ('dismiss', 'Dismiss'),
        ('book', 'Book'),
        ('buy', 'Buy'),
        ('search', 'Search'),
    )

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    interaction_type = models.CharField(max_length=20, choices=INTERACTION_TYPES)
    item_type = models.CharField(max_length=20)
    item_id = models.IntegerField()
    metadata = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=['user', 'interaction_type']),
            models.Index(fields=['item_type', 'item_id']),
        ]


class RecommendationFeedback(models.Model):
    """Tracks recommendation impressions, clicks, saves, and dismissals for quality/bias monitoring (FR-48)."""

    FEEDBACK_TYPES = (
        ('impression', 'Impression'),
        ('click', 'Click'),
        ('save', 'Save'),
        ('dismiss', 'Dismiss'),
    )

    user = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL)
    item_type = models.CharField(max_length=20)
    item_id = models.IntegerField()
    feedback_type = models.CharField(max_length=20, choices=FEEDBACK_TYPES)
    ranking_mode = models.CharField(max_length=30, default='personalized')
    created_at = models.DateTimeField(auto_now_add=True)
