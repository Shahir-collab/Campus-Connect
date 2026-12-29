from rest_framework import permissions
from .utils import is_admin_user


class IsAdminRole(permissions.BasePermission):
    """Allow access only to platform administrators."""

    def has_permission(self, request, view):
        return is_admin_user(request.user)


class IsHostelPartnerOrAdmin(permissions.BasePermission):
    """Allow verified hostel owners or admins to manage hostel listings."""

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if is_admin_user(user):
            return True
        return user.user_type == 'hostel_owner'


class IsBusinessPartnerOrAdmin(permissions.BasePermission):
    """Allow business owners or admins to manage business profiles."""

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if is_admin_user(user):
            return True
        return user.user_type in ('business_owner', 'business')


class IsOrganizerOrAdmin(permissions.BasePermission):
    """Allow event organizers or admins to manage events and circulars."""

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if is_admin_user(user):
            return True
        return user.user_type == 'event_organizer'
