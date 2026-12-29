from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from . import views

urlpatterns = [
    path('register/', views.register, name='register'),
    path('login/', views.login, name='login'),
    path('google/', views.google_login, name='google-login'),
    path('logout/', views.logout, name='logout'),
    path('sessions/revoke-all/', views.revoke_all_sessions, name='revoke-all-sessions'),
    path('me/', views.me, name='user-me'),
    path('me/export/', views.export_my_data, name='export-my-data'),
    path('profile/', views.profile, name='profile'),
    path('verify-student/', views.verify_student, name='verify-student'),
    path('password-reset/', views.request_password_reset, name='password-reset'),
    path('password-reset/confirm/', views.confirm_password_reset, name='password-reset-confirm'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
]
