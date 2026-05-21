from rest_framework import serializers
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth import get_user_model
from django.conf import settings
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

User = get_user_model()


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)
    password2 = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = User
        fields = ('email', 'full_name', 'password', 'password2')

    def validate(self, attrs):
        if attrs['password'] != attrs['password2']:
            raise serializers.ValidationError({'password2': 'Passwords do not match.'})
        return attrs

    def create(self, validated_data):
        validated_data.pop('password2')
        return User.objects.create_user(**validated_data)


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ('id', 'email', 'full_name', 'is_email_verified', 'created_at')
        read_only_fields = ('id', 'is_email_verified', 'created_at')


class EmailTokenObtainPairSerializer(TokenObtainPairSerializer):
    """Accept `email` (or legacy `username` key) in login body."""
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # SimpleJWT uses 'username' field by default, replace it with 'email'
        self.fields['email'] = serializers.EmailField()
        # Remove the default 'username' field if it exists
        if 'username' in self.fields:
            del self.fields['username']

    def validate(self, attrs):
        # Handle legacy 'username' key if present (for backward compatibility)
        if 'username' in attrs and 'email' not in attrs:
            attrs['email'] = attrs.pop('username')
        
        # SimpleJWT's parent class expects the USERNAME_FIELD to be present
        # Since our User model has USERNAME_FIELD = 'email', we need to ensure it's there
        if 'email' not in attrs:
            raise serializers.ValidationError({'email': 'This field is required.'})
        
        # Call parent validation
        data = super().validate(attrs)
        
        # Check email verification status
        if settings.EMAIL_VERIFICATION_REQUIRED and not self.user.is_email_verified:
            raise serializers.ValidationError({
                'email': 'Please verify your email with the OTP sent to your inbox before signing in.'
            })
        
        return data


class EmailSerializer(serializers.Serializer):
    email = serializers.EmailField()


class VerifyEmailOTPSerializer(serializers.Serializer):
    email = serializers.EmailField()
    otp = serializers.CharField(min_length=6, max_length=6)


class PasswordResetConfirmSerializer(serializers.Serializer):
    email = serializers.EmailField()
    otp = serializers.CharField(min_length=6, max_length=6)
    password = serializers.CharField(write_only=True, min_length=8)
    password2 = serializers.CharField(write_only=True, min_length=8)

    def validate(self, attrs):
        if attrs['password'] != attrs['password2']:
            raise serializers.ValidationError({'password2': 'Passwords do not match.'})
        validate_password(attrs['password'])
        return attrs
