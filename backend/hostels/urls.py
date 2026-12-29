from django.urls import path
from . import views

urlpatterns = [
    path('', views.HostelListCreateView.as_view(), name='hostel-list'),
    path('compare/', views.compare_hostels, name='hostel-compare'),
    path('book/', views.book_hostel, name='book-hostel'),
    path('bookings/<int:pk>/<str:action>/', views.booking_action, name='booking-action'),
    path('my-bookings/', views.UserBookingsView.as_view(), name='user-bookings'),
    path('enquiries/', views.enquiries_inbox, name='enquiries-inbox'),
    path('enquiries/<int:pk>/', views.enquiry_detail_reply, name='enquiry-detail'),
    path('reviews/<int:review_id>/reply/', views.reply_to_hostel_review, name='hostel-review-reply'),
    path('maintenance/', views.maintenance_requests_view, name='hostel-maintenance'),
    path('maintenance/<int:pk>/', views.maintenance_update, name='hostel-maintenance-update'),
    path('roommates/', views.roommate_discovery_view, name='roommate-discovery'),
    path('<int:pk>/', views.HostelDetailView.as_view(), name='hostel-detail'),
    path('<int:hostel_id>/enquire/', views.hostel_enquiries_for_hostel, name='hostel-enquire'),
    path('<int:hostel_id>/reviews/', views.HostelReviewListCreateView.as_view(), name='hostel-reviews'),
]
