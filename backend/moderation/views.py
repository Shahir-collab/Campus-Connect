from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from accounts.models import CustomUser
from accounts.serializers import UserSerializer
from campus_connect.permissions import IsAdminRole
from campus_connect.utils import is_admin_user
from community.models import ForumPost, Notification
from hostels.models import Hostel, HostelReview
from maps.models import Business, PlaceReview
from marketplace.models import MarketplaceItem
from .models import Appeal, AuditLog, PlatformSetting, Report
from .serializers import AppealSerializer, AuditLogSerializer, PlatformSettingSerializer, ReportSerializer
from .utils import log_audit


def _apply_target_removal(target_type, target_id, reason=''):
    """Remove or hide a reported/prohibited entity across apps."""
    if target_type == 'marketplace':
        item = MarketplaceItem.objects.filter(id=target_id).first()
        if item:
            item.status = 'removed'
            item.moderation_reason = reason or 'Removed by moderator for policy breach.'
            item.save(update_fields=['status', 'moderation_reason'])
            return item.seller
    elif target_type == 'hostel':
        hostel = Hostel.objects.filter(id=target_id).first()
        if hostel:
            hostel.is_active = False
            hostel.save(update_fields=['is_active'])
            return hostel.owner
    elif target_type == 'place':
        place = Business.objects.filter(id=target_id).first()
        if place:
            place.is_active = False
            place.save(update_fields=['is_active'])
            return place.owner
    elif target_type == 'hostel_review':
        rev = HostelReview.objects.filter(id=target_id).first()
        if rev:
            rev.moderation_status = 'removed'
            rev.save(update_fields=['moderation_status'])
            return rev.user
    elif target_type == 'place_review':
        rev = PlaceReview.objects.filter(id=target_id).first()
        if rev:
            rev.moderation_status = 'removed'
            rev.save(update_fields=['moderation_status'])
            return rev.user
    elif target_type == 'forum_post':
        post = ForumPost.objects.filter(id=target_id).first()
        if post:
            post.is_active = False
            post.save(update_fields=['is_active'])
            return post.author
    return None


@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def reports_list_create(request):
    """Submit a content/user report (any user) or list reports (admin sees all, user sees own)."""
    if request.method == 'POST':
        serializer = ReportSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        report = serializer.save(reporter=request.user)
        return Response(ReportSerializer(report).data, status=status.HTTP_201_CREATED)

    qs = Report.objects.all() if is_admin_user(request.user) else Report.objects.filter(reporter=request.user)
    status_filter = request.query_params.get('status')
    if status_filter:
        qs = qs.filter(status=status_filter)
    return Response(ReportSerializer(qs, many=True).data)


@api_view(['PATCH'])
@permission_classes([IsAdminRole])
def report_review(request, pk):
    """Admin review of a report, with optional content removal and audit logging (FR-04, AC-07, AC-15)."""
    report = get_object_or_404(Report, pk=pk)
    new_status = request.data.get('status', report.status)
    resolution_note = request.data.get('resolution_note', report.resolution_note)
    remove_target = bool(request.data.get('remove_target', False))

    if new_status not in ('open', 'reviewing', 'resolved', 'dismissed'):
        return Response({'error': 'Invalid report status.'}, status=status.HTTP_400_BAD_REQUEST)

    report.status = new_status
    report.resolution_note = resolution_note
    report.reviewed_by = request.user
    report.save()

    if remove_target:
        affected_user = _apply_target_removal(report.target_type, report.target_id, resolution_note)
        if affected_user:
            Notification.objects.create(
                user=affected_user,
                notif_type='moderation',
                title='Listing / Content Removed',
                message=f'Your {report.target_type} #{report.target_id} was removed: {resolution_note or report.reason}',
            )

    log_audit(
        request.user,
        action='report_reviewed',
        target_type=report.target_type,
        target_id=report.target_id,
        details={'report_id': report.id, 'status': new_status, 'remove_target': remove_target, 'note': resolution_note},
    )
    return Response(ReportSerializer(report).data)


@api_view(['POST'])
@permission_classes([IsAdminRole])
def remove_listing(request):
    """Moderator endpoint to directly remove prohibited/violating content with audit log (FR-63, AC-15)."""
    target_type = request.data.get('target_type')
    target_id = request.data.get('target_id')
    reason = (request.data.get('reason') or 'Violates prohibited items or community policy.').strip()
    if not target_type or not target_id:
        return Response({'error': 'target_type and target_id are required.'}, status=status.HTTP_400_BAD_REQUEST)

    affected_user = _apply_target_removal(target_type, int(target_id), reason)
    if affected_user:
        Notification.objects.create(
            user=affected_user,
            notif_type='moderation',
            title='Content Moderation Notice',
            message=f'Your {target_type} #{target_id} was removed by moderation: {reason}',
        )

    log_audit(
        request.user,
        action='content_removed',
        target_type=target_type,
        target_id=int(target_id),
        details={'reason': reason},
    )
    return Response({'message': f'{target_type} #{target_id} removed and logged.'})


@api_view(['POST'])
@permission_classes([IsAdminRole])
def suspend_user(request, user_id):
    """Suspend or unsuspend an account and log the action in AuditLog (FR-04, AC-15)."""
    target = get_object_or_404(CustomUser, pk=user_id)
    if target.id == request.user.id:
        return Response({'error': 'You cannot suspend your own administrator account.'}, status=status.HTTP_400_BAD_REQUEST)

    suspend = bool(request.data.get('suspend', True))
    reason = (request.data.get('reason') or '').strip()
    target.is_suspended = suspend
    target.suspension_reason = reason if suspend else ''
    if suspend:
        target.token_version += 1
    target.save()

    action = 'account_suspended' if suspend else 'account_unsuspended'
    log_audit(
        request.user,
        action=action,
        target_type='user',
        target_id=target.id,
        details={'username': target.username, 'reason': reason},
    )
    return Response({'message': f'User {target.username} {action}.', 'user': UserSerializer(target).data})


@api_view(['GET', 'PATCH'])
@permission_classes([IsAdminRole])
def verifications_list(request):
    """List pending/all partner and student verification requests (FR-59, FR-67)."""
    qs = CustomUser.objects.filter(is_deleted=False).exclude(user_type='admin')
    v_status = request.query_params.get('status')
    if v_status:
        qs = qs.filter(verification_status=v_status)
    else:
        qs = qs.filter(verification_status__in=['pending', 'unverified'])
    return Response(UserSerializer(qs.order_by('-created_at'), many=True).data)


@api_view(['PATCH'])
@permission_classes([IsAdminRole])
def verification_decision(request, user_id):
    """Approve or reject partner/student verification and verify their listings (FR-59, AC-13)."""
    target = get_object_or_404(CustomUser, pk=user_id)
    decision = (request.data.get('decision') or '').lower()
    notes = (request.data.get('notes') or '').strip()

    if decision not in ('approve', 'reject'):
        return Response({'error': 'decision must be "approve" or "reject".'}, status=status.HTTP_400_BAD_REQUEST)

    approved = decision == 'approve'
    target.verification_status = 'verified' if approved else 'rejected'
    target.verification_notes = notes or ('Verified by admin' if approved else 'Verification rejected')
    if target.is_partner_role:
        target.is_partner_verified = approved
        # Propagate verified badge to partner's hostels and businesses
        Hostel.objects.filter(owner=target).update(is_verified=approved)
        Business.objects.filter(owner=target).update(is_verified=approved)
    else:
        target.is_student_verified = approved
    target.save()

    Notification.objects.create(
        user=target,
        notif_type='moderation',
        title='Verification Status Updated',
        message=f'Your account verification was {"approved" if approved else "rejected"}. {notes}',
    )

    log_audit(
        request.user,
        action=f'verification_{decision}d',
        target_type='user',
        target_id=target.id,
        details={'username': target.username, 'role': target.user_type, 'notes': notes},
    )
    return Response(UserSerializer(target).data)


@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def appeals_list_create(request):
    """Submit a moderation appeal (FR-65) or list appeals."""
    if request.method == 'POST':
        serializer = AppealSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        appeal = serializer.save(user=request.user)
        return Response(AppealSerializer(appeal).data, status=status.HTTP_201_CREATED)

    qs = Appeal.objects.all() if is_admin_user(request.user) else Appeal.objects.filter(user=request.user)
    return Response(AppealSerializer(qs, many=True).data)


@api_view(['PATCH'])
@permission_classes([IsAdminRole])
def appeal_decision(request, pk):
    """Admin resolves an appeal and logs the outcome."""
    appeal = get_object_or_404(Appeal, pk=pk)
    new_status = request.data.get('status')
    admin_response = (request.data.get('admin_response') or '').strip()
    if new_status not in ('approved', 'rejected'):
        return Response({'error': 'status must be approved or rejected.'}, status=status.HTTP_400_BAD_REQUEST)

    appeal.status = new_status
    appeal.admin_response = admin_response
    appeal.reviewed_by = request.user
    appeal.save()

    if new_status == 'approved' and appeal.appeal_type == 'suspension':
        appeal.user.is_suspended = False
        appeal.user.suspension_reason = ''
        appeal.user.save(update_fields=['is_suspended', 'suspension_reason'])

    log_audit(
        request.user,
        action='appeal_decided',
        target_type='appeal',
        target_id=appeal.id,
        details={'status': new_status, 'response': admin_response},
    )
    return Response(AppealSerializer(appeal).data)


@api_view(['GET'])
@permission_classes([IsAdminRole])
def audit_logs_list(request):
    """Return moderation audit log entries (FR-66)."""
    logs = AuditLog.objects.all()[:100]
    return Response(AuditLogSerializer(logs, many=True).data)


@api_view(['GET', 'PATCH'])
@permission_classes([AllowAny])
def platform_settings_view(request):
    """Publicly readable policies & deposit rules; admin-only updates (FR-12, FR-63)."""
    cfg = PlatformSetting.get_solo()
    if request.method == 'GET':
        return Response(PlatformSettingSerializer(cfg).data)

    if not is_admin_user(request.user):
        return Response({'error': 'Administrator permissions required.'}, status=status.HTTP_403_FORBIDDEN)

    serializer = PlatformSettingSerializer(cfg, data=request.data, partial=True)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    serializer.save()
    log_audit(request.user, action='settings_updated', target_type='platform_setting', target_id=cfg.id, details=request.data)
    return Response(serializer.data)


@api_view(['GET'])
@permission_classes([IsAdminRole])
def admin_dashboard(request):
    """Aggregated admin dashboard for pending verifications, reports, appeals, and categories (FR-67)."""
    pending_verifications = CustomUser.objects.filter(
        is_deleted=False, verification_status='pending'
    ).order_by('-created_at')
    open_reports = Report.objects.filter(status__in=['open', 'reviewing'])
    pending_appeals = Appeal.objects.filter(status='pending')
    recent_logs = AuditLog.objects.all()[:20]

    return Response({
        'stats': {
            'pending_verifications': pending_verifications.count(),
            'open_reports': open_reports.count(),
            'pending_appeals': pending_appeals.count(),
            'total_users': CustomUser.objects.filter(is_deleted=False).count(),
            'suspended_users': CustomUser.objects.filter(is_suspended=True).count(),
            'active_hostels': Hostel.objects.filter(is_active=True).count(),
            'active_deals': MarketplaceItem.objects.filter(status='available').count(),
            'active_places': Business.objects.filter(is_active=True).count(),
        },
        'pending_verifications': UserSerializer(pending_verifications, many=True).data,
        'reports': ReportSerializer(open_reports, many=True).data,
        'appeals': AppealSerializer(pending_appeals, many=True).data,
        'audit_logs': AuditLogSerializer(recent_logs, many=True).data,
        'settings': PlatformSettingSerializer(PlatformSetting.get_solo()).data,
    })
