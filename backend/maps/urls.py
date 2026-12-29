from django.urls import path
from . import views

urlpatterns = [
    path('businesses/', views.BusinessListCreateView.as_view(), name='business-list'),
    path('businesses/<int:pk>/', views.BusinessDetailView.as_view(), name='business-detail'),
    path('businesses/<int:pk>/analytics/', views.business_analytics, name='business-analytics'),
    path('businesses/<int:business_id>/reviews/', views.PlaceReviewListCreateView.as_view(), name='place-reviews'),
    path('offers/', views.offers_list_create, name='offers-list-create'),
    path('offers/<int:pk>/', views.offer_detail, name='offer-detail'),
    path('facilities/', views.CampusFacilityListView.as_view(), name='facility-list'),
    path('bus-stops/', views.BusStopListView.as_view(), name='bus-stop-list'),
    path('canteens/', views.CanteenListView.as_view(), name='canteen-list'),
    path('canteens/<int:canteen_id>/menu/', views.canteen_menu_manage, name='canteen-menu-manage'),
    path('nearby/', views.nearby_places, name='nearby-places'),
]
