from django.urls import path
from . import views

urlpatterns = [
    path('', views.MarketplaceItemListView.as_view(), name='marketplace-list'),
    path('my-items/', views.UserItemsView.as_view(), name='user-items'),
    path('upload-image/', views.upload_listing_image, name='upload-listing-image'),
    path('express-interest/', views.express_interest, name='express-interest'),
    path('enquiries/', views.marketplace_enquiries, name='marketplace-enquiries'),
    path('enquiries/<int:pk>/', views.marketplace_enquiry_reply, name='marketplace-enquiry-reply'),
    path('policy/', views.prohibited_policy, name='marketplace-policy'),
    path('meetup-spots/', views.meetup_spots_list, name='meetup-spots'),
    path('<int:pk>/', views.MarketplaceItemDetailView.as_view(), name='marketplace-detail'),
    path('<int:pk>/renew/', views.renew_listing, name='marketplace-renew'),
]
