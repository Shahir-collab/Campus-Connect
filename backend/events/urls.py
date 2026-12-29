from django.urls import path
from . import views

urlpatterns = [
    path('', views.EventListView.as_view(), name='event-list'),
    path('register/', views.register_for_event, name='register-event'),
    path('my-registrations/', views.UserEventRegistrationsView.as_view(), name='user-registrations'),
    path('notices/', views.notices_list_create, name='notices-list-create'),
    path('clubs/', views.clubs_list_create, name='clubs-list-create'),
    path('clubs/<int:pk>/join/', views.club_join, name='club-join'),
    path('faculty/', views.faculty_list, name='faculty-list'),
    path('<int:pk>/', views.EventDetailView.as_view(), name='event-detail'),
    path('<int:pk>/rsvp/', views.event_rsvp, name='event-rsvp'),
]
