from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import CustomUser, LoginThrottle, PasswordResetToken


@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    list_display = ['username', 'email', 'user_type', 'is_student_verified', 'is_partner_verified', 'is_suspended']
    list_filter = ['user_type', 'is_student_verified', 'is_partner_verified', 'is_suspended', 'is_deleted']
    fieldsets = UserAdmin.fieldsets + (
        ('Campus Connect Profile', {
            'fields': (
                'user_type', 'auth_provider', 'phone', 'college_id', 'department', 'semester',
                'is_student_verified', 'is_partner_verified', 'verification_status',
                'is_suspended', 'suspension_reason', 'is_deleted', 'token_version',
                'personalization_opt_out', 'notification_preferences',
            ),
        }),
    )


admin.site.register(LoginThrottle)
admin.site.register(PasswordResetToken)
