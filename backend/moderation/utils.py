from .models import AuditLog


def log_audit(actor, action, target_type, target_id=None, details=None):
    """Record an immutable administrative or moderation audit log entry (FR-66)."""
    return AuditLog.objects.create(
        actor=actor if getattr(actor, 'is_authenticated', False) else None,
        action=action,
        target_type=target_type,
        target_id=target_id,
        details=details or {},
    )
