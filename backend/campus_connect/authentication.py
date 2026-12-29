from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import AuthenticationFailed


class SessionVersionJWTAuthentication(JWTAuthentication):
    """JWT authentication enforcing active status, non-suspension, and session token_version."""

    def get_user(self, validated_token):
        user = super().get_user(validated_token)
        if getattr(user, 'is_deleted', False) or not user.is_active:
            raise AuthenticationFailed('Account is deactivated or deleted.', code='user_inactive')
        if getattr(user, 'is_suspended', False):
            raise AuthenticationFailed('Account is suspended by moderation.', code='user_suspended')

        token_version = validated_token.get('token_version')
        if token_version is not None and token_version != getattr(user, 'token_version', 1):
            raise AuthenticationFailed('Session has been terminated. Please sign in again.', code='session_revoked')
        return user
