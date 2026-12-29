from django.urls import path
from . import views

urlpatterns = [
    path('notifications/', views.notifications_list, name='notifications-list'),
    path('notifications/read-all/', views.notification_mark_read, name='notifications-read-all'),
    path('notifications/<int:pk>/read/', views.notification_mark_read, name='notification-read'),
    path('forum/', views.forum_list_create, name='forum-list-create'),
    path('forum/<int:post_id>/comments/', views.forum_comment_create, name='forum-comment-create'),
    path('forum/<int:post_id>/upvote/', views.forum_upvote, name='forum-upvote'),
    path('messages/', views.direct_messages_view, name='direct-messages'),
    path('block/', views.block_user_view, name='block-user'),
    path('lost-found/', views.lost_found_list_create, name='lost-found-list'),
    path('lost-found/<int:item_id>/claim/', views.lost_found_claim, name='lost-found-claim'),
    path('lost-found/claims/<int:claim_id>/decide/', views.lost_found_claim_decide, name='lost-found-claim-decide'),
    path('rides/', views.shared_rides_list_create, name='shared-rides-list'),
    path('rides/<int:ride_id>/join/', views.shared_ride_join, name='shared-ride-join'),
    path('assistant/', views.ai_campus_assistant, name='ai-campus-assistant'),
]
