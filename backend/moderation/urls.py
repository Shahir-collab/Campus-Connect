from django.urls import path
from . import views

urlpatterns = [
    path('dashboard/', views.admin_dashboard, name='admin-dashboard'),
    path('reports/', views.reports_list_create, name='moderation-reports'),
    path('reports/<int:pk>/', views.report_review, name='moderation-report-review'),
    path('listings/remove/', views.remove_listing, name='moderation-remove-listing'),
    path('users/<int:user_id>/suspend/', views.suspend_user, name='moderation-suspend-user'),
    path('verifications/', views.verifications_list, name='moderation-verifications'),
    path('verifications/<int:user_id>/', views.verification_decision, name='moderation-verification-decision'),
    path('appeals/', views.appeals_list_create, name='moderation-appeals'),
    path('appeals/<int:pk>/', views.appeal_decision, name='moderation-appeal-decision'),
    path('audit-logs/', views.audit_logs_list, name='moderation-audit-logs'),
    path('settings/', views.platform_settings_view, name='moderation-settings'),
]
