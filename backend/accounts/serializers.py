from rest_framework import serializers
from .models import CustomUser


CUSAT_DOMAINS = ('@ug.cusat.ac.in', '@cusat.ac.in')


class UserRegistrationSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)
    password_confirm = serializers.CharField(write_only=True)

    class Meta:
        model = CustomUser
        fields = [
            'username', 'email', 'password', 'password_confirm',
            'first_name', 'last_name', 'user_type', 'phone',
            'college_id', 'department', 'semester',
        ]

    def validate_email(self, value):
        return value.strip().lower()

    def validate_user_type(self, value):
        # Never allow self-registration as administrator
        if value == 'admin':
            raise serializers.ValidationError('Administrator accounts cannot be self-registered.')
        if value == 'business':
            return 'business_owner'
        return value

    def validate(self, attrs):
        if attrs['password'] != attrs['password_confirm']:
            raise serializers.ValidationError({'password_confirm': "Passwords don't match."})
        return attrs

    def create(self, validated_data):
        validated_data.pop('password_confirm')
        email = validated_data['email']
        user_type = validated_data.get('user_type', 'student')

        user = CustomUser.objects.create_user(**validated_data)
        if any(email.endswith(dom) for dom in CUSAT_DOMAINS):
            user.is_student_verified = True
            if user_type == 'student':
                user.verification_status = 'verified'
        if user.is_partner_role:
            user.verification_status = 'pending'
            user.is_partner_verified = False
        user.save()
        return user


class UserSerializer(serializers.ModelSerializer):
    display_name = serializers.SerializerMethodField()

    class Meta:
        model = CustomUser
        fields = [
            'id', 'username', 'email', 'first_name', 'last_name', 'display_name',
            'user_type', 'auth_provider', 'phone', 'college_id', 'department', 'semester',
            'bio', 'profile_image', 'avatar_url', 'is_student_verified', 'is_partner_verified',
            'verification_status', 'verification_notes', 'is_suspended',
            'notification_preferences', 'personalization_opt_out', 'created_at',
        ]
        read_only_fields = [
            'id', 'username', 'user_type', 'auth_provider', 'is_student_verified',
            'is_partner_verified', 'verification_status', 'verification_notes',
            'is_suspended', 'created_at',
        ]

    def get_display_name(self, obj):
        full = f'{obj.first_name} {obj.last_name}'.strip()
        return full or obj.username
