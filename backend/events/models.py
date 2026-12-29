from django.contrib.auth import get_user_model
from django.db import models

User = get_user_model()


class Event(models.Model):
    EVENT_TYPES = (
        ('technical', 'Technical'),
        ('cultural', 'Cultural'),
        ('sports', 'Sports'),
        ('academic', 'Academic'),
        ('workshop', 'Workshop'),
        ('social', 'Social'),
        ('other', 'Other'),
    )
    EVENT_STATUS = (
        ('published', 'Published'),
        ('cancelled', 'Cancelled'),
        ('draft', 'Draft'),
    )

    title = models.CharField(max_length=200)
    description = models.TextField()
    event_type = models.CharField(max_length=20, choices=EVENT_TYPES)
    organizer = models.ForeignKey(User, related_name='organized_events', on_delete=models.CASCADE)
    organizer_label = models.CharField(max_length=150, default='CUCEK Student Club')
    venue = models.CharField(max_length=200)
    venue_map_url = models.URLField(blank=True)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    start_date = models.DateTimeField()
    end_date = models.DateTimeField()
    max_participants = models.PositiveIntegerField(null=True, blank=True)
    registration_fee = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    registration_instructions = models.TextField(blank=True)
    poster_url = models.CharField(max_length=500, blank=True)
    contact_email = models.EmailField()
    contact_phone = models.CharField(max_length=20)
    status = models.CharField(max_length=20, choices=EVENT_STATUS, default='published')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['start_date']

    @property
    def participant_count(self):
        return self.registrations.filter(status='confirmed').count()

    def __str__(self):
        return self.title


class EventRegistration(models.Model):
    REGISTRATION_STATUS = (
        ('confirmed', 'Confirmed'),
        ('cancelled', 'Cancelled'),
    )

    user = models.ForeignKey(User, related_name='event_registrations', on_delete=models.CASCADE)
    event = models.ForeignKey(Event, related_name='registrations', on_delete=models.CASCADE)
    registration_date = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20, choices=REGISTRATION_STATUS, default='confirmed')
    note = models.CharField(max_length=200, blank=True)

    class Meta:
        unique_together = ['user', 'event']

    def __str__(self):
        return f'{self.user.username} - {self.event.title}'


class Notice(models.Model):
    """Digital notice board for campus circulars and academic updates (FR-33, FR-35)."""

    CATEGORIES = (
        ('circular', 'Student Circular'),
        ('academic', 'Academic & Timetable'),
        ('exam', 'Exam Schedule'),
        ('placement', 'Placement & Career'),
        ('hostel', 'Hostel & Transport'),
        ('general', 'General'),
    )

    title = models.CharField(max_length=200)
    content = models.TextField()
    category = models.CharField(max_length=20, choices=CATEGORIES, default='general')
    author = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    source = models.CharField(max_length=150, default='CUCEK Student Affairs')
    is_pinned = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    published_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-is_pinned', '-published_at']


class Club(models.Model):
    """Student clubs and societies at CUCEK (FR-34)."""

    name = models.CharField(max_length=150)
    tagline = models.CharField(max_length=200)
    description = models.TextField()
    category = models.CharField(max_length=50, default='Technical')
    lead_contact = models.CharField(max_length=120, blank=True)
    meeting_schedule = models.CharField(max_length=150, blank=True)
    is_recruiting = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class ClubMembership(models.Model):
    club = models.ForeignKey(Club, related_name='memberships', on_delete=models.CASCADE)
    user = models.ForeignKey(User, related_name='club_memberships', on_delete=models.CASCADE)
    interest_note = models.CharField(max_length=200, blank=True)
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ['club', 'user']


class FacultyMember(models.Model):
    """CUCEK department faculty directory for student reference."""

    profile_id = models.PositiveIntegerField(unique=True)
    name = models.CharField(max_length=150)
    designation = models.CharField(max_length=100)
    department = models.CharField(max_length=120)
    bio = models.TextField(blank=True)
    profile_url = models.URLField()

    class Meta:
        ordering = ['department', 'id']

    def __str__(self):
        return f'{self.name} ({self.department})'

