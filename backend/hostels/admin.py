from django.contrib import admin
from .models import Hostel, HostelBooking, HostelReview

@admin.register(Hostel)
class HostelAdmin(admin.ModelAdmin):
    list_display = ['name', 'price_per_month', 'total_rooms', 'available_rooms', 'is_active']
    list_filter = ['is_active', 'price_per_month']
    search_fields = ['name', 'address']

@admin.register(HostelBooking)
class HostelBookingAdmin(admin.ModelAdmin):
    list_display = ['user', 'hostel', 'status', 'check_in_date', 'total_amount']
    list_filter = ['status', 'booking_date']
    search_fields = ['user__username', 'hostel__name']

@admin.register(HostelReview)
class HostelReviewAdmin(admin.ModelAdmin):
    list_display = ['user', 'hostel', 'rating', 'created_at']
    list_filter = ['rating', 'created_at']
    search_fields = ['user__username', 'hostel__name']