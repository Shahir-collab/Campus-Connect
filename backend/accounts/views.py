import re
import uuid
from datetime import timedelta
from django.conf import settings
from django.contrib.auth import authenticate
from django.db.models import Q
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from campus_connect.utils import build_tokens_for_user
from .models import CustomUser, LoginThrottle, PasswordResetToken
from .serializers import CUSAT_DOMAINS, UserRegistrationSerializer, UserSerializer


def _get_throttle(identifier):
    key = (identifier or '').strip().lower()[:150]
    if not key:
        return None
    obj, _ = LoginThrottle.objects.get_or_create(identifier=key)
    return obj


def _check_lockout(throttle):
    if not throttle or not throttle.locked_until:
        return None
    now = timezone.now()
    if throttle.locked_until > now:
        remaining = int((throttle.locked_until - now).total_seconds())
        return remaining
    throttle.failed_attempts = 0
    throttle.locked_until = None
    throttle.save(update_fields=['failed_attempts', 'locked_until'])
    return None


def _record_failed_attempt(throttle):
    if not throttle:
        return False
    now = timezone.now()
    window = timedelta(minutes=settings.LOGIN_LOCKOUT_MINUTES)
    if throttle.last_failed_at and (now - throttle.last_failed_at) > window:
        throttle.failed_attempts = 0
    throttle.failed_attempts += 1
    throttle.last_failed_at = now
    locked = False
    if throttle.failed_attempts >= settings.MAX_FAILED_LOGINS:
        throttle.locked_until = now + window
        locked = True
    throttle.save()
    return locked


def _clear_throttle(throttle):
    if throttle and (throttle.failed_attempts or throttle.locked_until):
        throttle.failed_attempts = 0
        throttle.locked_until = None
        throttle.save(update_fields=['failed_attempts', 'locked_until'])


def _resolve_user_by_identifier(identifier):
    ident = (identifier or '').strip()
    if not ident:
        return None
    return CustomUser.objects.filter(Q(username__iexact=ident) | Q(email__iexact=ident)).first()


@api_view(['POST'])
@authentication_classes([])
@permission_classes([AllowAny])
def register(request):
    """Register a new student or partner account."""
    serializer = UserRegistrationSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    user = serializer.save()
    tokens = build_tokens_for_user(user)
    return Response({
        'message': 'Account created successfully.',
        **tokens,
        'user': UserSerializer(user).data,
    }, status=status.HTTP_201_CREATED)


@api_view(['POST'])
@authentication_classes([])
@permission_classes([AllowAny])
def login(request):
    """Sign in via username or email with rate limiting and account status checks."""
    identifier = (request.data.get('username') or request.data.get('email') or '').strip()
    password = request.data.get('password') or ''

    if not identifier or not password:
        return Response({'error': 'Username/email and password are required.'}, status=status.HTTP_400_BAD_REQUEST)

    throttle = _get_throttle(identifier)
    remaining = _check_lockout(throttle)
    if remaining is not None:
        return Response({
            'error': 'Too many failed sign-in attempts. Please wait before trying again.',
            'retry_after_seconds': remaining,
        }, status=status.HTTP_429_TOO_MANY_REQUESTS)

    candidate = _resolve_user_by_identifier(identifier)
    if candidate and candidate.is_deleted:
        return Response({'error': 'This account has been deleted.'}, status=status.HTTP_401_UNAUTHORIZED)
    if candidate and candidate.is_suspended:
        return Response({
            'error': f'Account suspended: {candidate.suspension_reason or "Contact moderation support."}'
        }, status=status.HTTP_403_FORBIDDEN)

    auth_username = candidate.username if candidate else identifier
    user = authenticate(username=auth_username, password=password)
    if not user:
        locked = _record_failed_attempt(throttle)
        msg = 'Invalid credentials.'
        if locked:
            return Response({
                'error': f'Account temporarily locked after {settings.MAX_FAILED_LOGINS} failed attempts.',
                'retry_after_seconds': settings.LOGIN_LOCKOUT_MINUTES * 60,
            }, status=status.HTTP_429_TOO_MANY_REQUESTS)
        return Response({'error': msg}, status=status.HTTP_401_UNAUTHORIZED)

    if not user.is_active:
        return Response({'error': 'Account is inactive.'}, status=status.HTTP_401_UNAUTHORIZED)

    _clear_throttle(throttle)
    tokens = build_tokens_for_user(user)
    return Response({
        **tokens,
        'user': UserSerializer(user).data,
    })


@api_view(['POST'])
@authentication_classes([])
@permission_classes([AllowAny])
def google_login(request):
    """Sign in or create a student account using Google / Gmail OAuth credential or verified dev payload."""
    id_token_str = request.data.get('id_token')
    email = (request.data.get('email') or '').strip().lower()
    full_name = (request.data.get('name') or '').strip()
    google_sub = (request.data.get('google_sub') or '').strip()
    avatar_url = (request.data.get('avatar_url') or '').strip()

    if id_token_str and settings.GOOGLE_OAUTH_CLIENT_ID:
        try:
            from google.oauth2 import id_token
            from google.auth.transport import requests as google_requests

            info = id_token.verify_oauth2_token(
                id_token_str,
                google_requests.Request(),
                settings.GOOGLE_OAUTH_CLIENT_ID,
            )
            email = (info.get('email') or '').lower()
            full_name = info.get('name') or full_name
            google_sub = info.get('sub') or google_sub
            avatar_url = info.get('picture') or avatar_url
        except Exception:
            return Response({'error': 'Invalid Google authentication token.'}, status=status.HTTP_401_UNAUTHORIZED)
    elif not settings.ALLOW_DEV_GOOGLE_AUTH:
        return Response({'error': 'Google OAuth client ID is not configured.'}, status=status.HTTP_503_SERVICE_UNAVAILABLE)

    if not email or '@' not in email:
        return Response({'error': 'A valid Gmail or Google account email is required.'}, status=status.HTTP_400_BAD_REQUEST)

    allowed_domains = ('@gmail.com', '@googlemail.com', *CUSAT_DOMAINS)
    if not any(email.endswith(dom) for dom in allowed_domains):
        return Response(
            {'error': 'Please use a Gmail (@gmail.com) or CUSAT (@ug.cusat.ac.in / @cusat.ac.in) Google account.'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    user = CustomUser.objects.filter(email__iexact=email).first()
    if user:
        if user.is_deleted:
            return Response({'error': 'This account has been deleted.'}, status=status.HTTP_401_UNAUTHORIZED)
        if user.is_suspended:
            return Response({
                'error': f'Account suspended: {user.suspension_reason or "Contact moderation."}'
            }, status=status.HTTP_403_FORBIDDEN)
        if google_sub and not user.google_sub:
            user.google_sub = google_sub
        if avatar_url and not user.avatar_url:
            user.avatar_url = avatar_url
        user.save()
    else:
        base_username = re.sub(r'[^a-zA-Z0-9_]', '_', email.split('@')[0])[:24] or 'cucek_student'
        username = base_username
        suffix = 1
        while CustomUser.objects.filter(username__iexact=username).exists():
            username = f'{base_username[:20]}_{suffix}'
            suffix += 1

        parts = full_name.split(' ', 1) if full_name else [base_username, '']
        first_name = parts[0]
        last_name = parts[1] if len(parts) > 1 else ''
        is_cusat = any(email.endswith(dom) for dom in CUSAT_DOMAINS)

        user = CustomUser.objects.create(
            username=username,
            email=email,
            first_name=first_name,
            last_name=last_name,
            user_type='student',
            auth_provider='google',
            google_sub=google_sub or f'gmail_{uuid.uuid4().hex[:12]}',
            avatar_url=avatar_url,
            is_student_verified=is_cusat,
            verification_status='verified' if is_cusat else 'unverified',
        )
        user.set_unusable_password()
        user.save()

    tokens = build_tokens_for_user(user)
    return Response({
        'message': 'Signed in with Google successfully.',
        **tokens,
        'user': UserSerializer(user).data,
    })


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def logout(request):
    """Sign out and revoke active token session by incrementing token_version."""
    request.user.token_version += 1
    request.user.save(update_fields=['token_version'])
    return Response({'message': 'Signed out successfully. Active session invalidated.'})


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def revoke_all_sessions(request):
    """End all active sessions across all devices for this user (FR-50, AC-10)."""
    request.user.token_version += 1
    request.user.save(update_fields=['token_version'])
    return Response({'message': 'All active sessions have been ended. Please sign in again.'})


@api_view(['GET', 'PATCH', 'DELETE'])
@permission_classes([IsAuthenticated])
def me(request):
    """View, update, or permanently delete/anonymize own account (FR-03, FR-49, FR-51)."""
    user = request.user
    if request.method == 'GET':
        return Response(UserSerializer(user).data)

    if request.method == 'PATCH':
        serializer = UserSerializer(user, data=request.data, partial=True)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        serializer.save()
        return Response(serializer.data)

    # DELETE: Account deletion per FR-49 & AC-09
    user.anonymize_and_delete()
    return Response({'message': 'Your account has been deleted and personal data anonymized per retention policy.'})


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def profile(request):
    """Backwards-compatible profile endpoint."""
    return Response(UserSerializer(request.user).data)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def export_my_data(request):
    """Export personal data & user activity summary as JSON (FR-49)."""
    user = request.user
    from hostels.models import HostelBooking, HostelEnquiry, HostelReview
    from marketplace.models import MarketplaceItem
    from events.models import EventRegistration
    from community.models import SavedItem, SavedSearch

    data = {
        'exported_at': timezone.now().isoformat(),
        'retention_policy': (
            'Upon account deletion, personal identifiers (name, email, phone, college ID) are immediately '
            'anonymized and login access is permanently revoked. Public reviews and moderation audit trails '
            'are retained in anonymized form for platform integrity.'
        ),
        'profile': UserSerializer(user).data,
        'hostel_bookings': list(HostelBooking.objects.filter(user=user).values(
            'id', 'hostel__name', 'check_in_date', 'duration_months', 'total_amount', 'status', 'booking_date'
        )),
        'hostel_enquiries': list(HostelEnquiry.objects.filter(student=user).values(
            'id', 'hostel__name', 'message', 'status', 'owner_reply', 'created_at'
        )),
        'hostel_reviews': list(HostelReview.objects.filter(user=user).values(
            'id', 'hostel__name', 'rating', 'comment', 'created_at'
        )),
        'marketplace_listings': list(MarketplaceItem.objects.filter(seller=user).values(
            'id', 'title', 'category', 'listing_type', 'price', 'status', 'created_at'
        )),
        'event_registrations': list(EventRegistration.objects.filter(user=user).values(
            'id', 'event__title', 'status', 'registration_date'
        )),
        'saved_items': list(SavedItem.objects.filter(user=user).values('id', 'item_type', 'item_id', 'created_at')),
        'saved_searches': list(SavedSearch.objects.filter(user=user).values('id', 'name', 'target_type', 'query', 'filters')),
    }
    return Response(data)


@api_view(['POST'])
@authentication_classes([])
@permission_classes([AllowAny])
def request_password_reset(request):
    """Create a password recovery token for a valid non-deleted account (FR-01)."""
    identifier = (request.data.get('email') or request.data.get('username') or '').strip()
    user = _resolve_user_by_identifier(identifier)
    if not user or user.is_deleted:
        return Response({'message': 'If an account matches that email, recovery instructions have been generated.'})

    token = uuid.uuid4().hex
    PasswordResetToken.objects.create(
        user=user,
        token=token,
        expires_at=timezone.now() + timedelta(hours=1),
    )
    payload = {'message': 'Password recovery token generated (valid for 1 hour).'}
    if settings.DEBUG:
        payload['reset_token'] = token
    return Response(payload)


@api_view(['POST'])
@authentication_classes([])
@permission_classes([AllowAny])
def confirm_password_reset(request):
    """Confirm password reset with token and update user credentials."""
    token_str = (request.data.get('token') or '').strip()
    new_password = request.data.get('new_password') or ''

    if len(new_password) < 8:
        return Response({'error': 'Password must be at least 8 characters long.'}, status=status.HTTP_400_BAD_REQUEST)

    reset_obj = PasswordResetToken.objects.filter(token=token_str).first()
    if not reset_obj or not reset_obj.is_valid():
        return Response({'error': 'Invalid or expired reset token.'}, status=status.HTTP_400_BAD_REQUEST)

    user = reset_obj.user
    user.set_password(new_password)
    user.token_version += 1
    user.save()
    reset_obj.used = True
    reset_obj.save(update_fields=['used'])
    return Response({'message': 'Password updated successfully. Please sign in with your new password.'})


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def verify_student(request):
    """Verify CUCEK student status via CUSAT institutional email or admission ID submission (FR-05)."""
    user = request.user
    cusat_email = (request.data.get('cusat_email') or user.email or '').strip().lower()
    college_id = (request.data.get('college_id') or user.college_id or '').strip()
    department = (request.data.get('department') or user.department or '').strip()

    if college_id:
        user.college_id = college_id
    if department:
        user.department = department

    if any(cusat_email.endswith(dom) for dom in CUSAT_DOMAINS):
        user.is_student_verified = True
        if user.user_type == 'student':
            user.verification_status = 'verified'
        user.verification_notes = f'Verified via institutional email ({cusat_email})'
        user.save()
        return Response({'message': 'CUCEK / CUSAT student status verified!', 'user': UserSerializer(user).data})

    if not college_id:
        return Response(
            {'error': 'Provide a @ug.cusat.ac.in / @cusat.ac.in email or your CUCEK Admission ID.'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    user.verification_status = 'pending'
    user.verification_notes = f'Pending review for CUCEK ID {college_id}'
    user.save()
    return Response({'message': 'Student ID submitted for verification review.', 'user': UserSerializer(user).data})
