import math
import os
import uuid
from django.conf import settings
from django.core.files.storage import default_storage
from PIL import Image, UnidentifiedImageError
from rest_framework.exceptions import ValidationError
from rest_framework_simplejwt.tokens import RefreshToken

# CUCEK Pulincunnu Campus reference coordinates (Kuttanad, Alappuzha, Kerala)
CUCEK_LAT = 9.460810
CUCEK_LNG = 76.438000
CUCEK_RADIUS_KM = 5.0


def haversine_km(lat1, lng1, lat2, lng2):
    """Compute great-circle distance in kilometers between two lat/lng points."""
    if None in (lat1, lng1, lat2, lng2):
        return None
    r = 6371.0
    phi1 = math.radians(float(lat1))
    phi2 = math.radians(float(lat2))
    dphi = math.radians(float(lat2) - float(lat1))
    dlambda = math.radians(float(lng2) - float(lng1))
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return round(2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a)), 2)


def validate_and_save_image(file_obj, subdir='uploads'):
    """Validate uploaded image size/format via Pillow and save under media storage."""
    if not file_obj:
        raise ValidationError('No image file provided.')
    if file_obj.size > settings.MAX_UPLOAD_IMAGE_SIZE_BYTES:
        raise ValidationError('Image exceeds maximum allowed size of 5 MB.')

    try:
        file_obj.seek(0)
        img = Image.open(file_obj)
        fmt = (img.format or '').upper()
        img.verify()
    except (UnidentifiedImageError, OSError):
        raise ValidationError('Invalid or corrupted image file.')

    if fmt not in settings.ALLOWED_IMAGE_FORMATS:
        raise ValidationError(f'Unsupported image format {fmt}. Allowed: JPEG, PNG, WEBP.')

    file_obj.seek(0)
    ext = 'jpg' if fmt == 'JPEG' else fmt.lower()
    filename = f'{subdir}/{uuid.uuid4().hex}.{ext}'
    saved_path = default_storage.save(filename, file_obj)
    return f'{settings.MEDIA_URL}{saved_path}'.replace('//', '/')


def build_tokens_for_user(user):
    """Issue SimpleJWT access and refresh tokens stamped with current user token_version."""
    refresh = RefreshToken.for_user(user)
    refresh['token_version'] = user.token_version
    access = refresh.access_token
    access['token_version'] = user.token_version
    return {
        'access': str(access),
        'refresh': str(refresh),
    }


def is_admin_user(user):
    """Return True if user holds administrator privileges."""
    return bool(user and user.is_authenticated and (user.user_type == 'admin' or user.is_staff or user.is_superuser))
