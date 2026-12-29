from .models import Notification


def notify_user(user, notif_type, title, message, link=''):
    """Create an in-app notification respecting user notification preferences (FR-38, FR-51)."""
    if not user or getattr(user, 'is_deleted', False):
        return None
    prefs = user.notification_preferences or {}
    if not prefs.get('in_app', True):
        return None
    if notif_type in ('booking', 'enquiry') and not prefs.get('booking_updates', True):
        return None
    if notif_type == 'event' and not prefs.get('event_reminders', True):
        return None
    if notif_type == 'saved_search' and not prefs.get('saved_searches', True):
        return None

    return Notification.objects.create(
        user=user,
        notif_type=notif_type,
        title=title,
        message=message,
        link=link,
    )
