from django.urls import path
from . import views

urlpatterns = [
    path('', views.get_recommendations, name='get-recommendations'),
    path('track/', views.track_interaction, name='track-interaction'),
    path('feedback/', views.submit_feedback, name='recommendation-feedback'),
    path('preferences/', views.user_preferences, name='user-preferences'),
    path('sentiment/', views.sentiment_analysis, name='sentiment-analysis'),
    path('monitor/', views.monitor_recommendations, name='monitor-recommendations'),
    path('<str:rec_type>/', views.get_recommendations_by_type, name='recommendations-by-type'),
]
