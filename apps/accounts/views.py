import secrets
import logging

from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView
from django.contrib.auth import get_user_model
from django.core.mail import send_mail
from django.conf import settings
from django.utils import timezone
from datetime import timedelta

from .models import EmailOTP
from .serializers import (
    RegisterSerializer,
    UserSerializer,
    EmailTokenObtainPairSerializer,
    EmailSerializer,
    VerifyEmailOTPSerializer,
    PasswordResetConfirmSerializer,
)

logger = logging.getLogger(__name__)


class EmailTokenObtainPairView(TokenObtainPairView):
    serializer_class = EmailTokenObtainPairSerializer

User = get_user_model()


def create_and_send_otp(user, purpose: str) -> None:
    code = f'{secrets.randbelow(1000000):06d}'
    EmailOTP.objects.filter(
        user=user,
        purpose=purpose,
        consumed_at__isnull=True,
    ).update(consumed_at=timezone.now())

    EmailOTP.objects.create(
        user=user,
        purpose=purpose,
        code=code,
        expires_at=timezone.now() + timedelta(minutes=10),
    )

    subject = 'Your GymFuel OTP'
    if purpose == EmailOTP.Purpose.EMAIL_VERIFICATION:
        subject = 'Verify your GymFuel email'
        message = (
            f'Your GymFuel email verification OTP is {code}.\n\n'
            'This code expires in 10 minutes.'
        )
    else:
        subject = 'Reset your GymFuel password'
        message = (
            f'Your GymFuel password reset OTP is {code}.\n\n'
            'This code expires in 10 minutes. If you did not request this, you can ignore it.'
        )

    send_mail(
        subject=subject,
        message=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
        fail_silently=False,
    )


def validate_otp(user, purpose: str, code: str):
    otp = EmailOTP.objects.filter(
        user=user,
        purpose=purpose,
        code=code,
        consumed_at__isnull=True,
    ).order_by('-created_at').first()

    if not otp:
        return None, 'Invalid OTP.'
    if otp.attempts >= 5:
        return None, 'Too many invalid attempts. Please request a new OTP.'
    if otp.is_expired:
        return None, 'OTP expired. Please request a new one.'

    otp.attempts += 1
    otp.save(update_fields=['attempts'])
    return otp, None


def token_payload_for_user(user):
    refresh = RefreshToken.for_user(user)
    return {
        'access': str(refresh.access_token),
        'refresh': str(refresh),
        'user': UserSerializer(user).data,
    }


class RegisterView(generics.CreateAPIView):
    """POST /api/v1/auth/register/"""
    queryset         = User.objects.all()
    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        try:
            create_and_send_otp(user, EmailOTP.Purpose.EMAIL_VERIFICATION)
        except Exception:
            logger.exception('Failed to send email verification OTP to %s', user.email)

        return Response({
            'detail': 'Account created. Please verify your email with the OTP sent to your inbox.',
            'email_verification_required': True,
            'user': UserSerializer(user).data,
        }, status=status.HTTP_201_CREATED)


class MeView(generics.RetrieveUpdateAPIView):
    """GET/PATCH /api/v1/auth/me/"""
    serializer_class   = UserSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return self.request.user


class LogoutView(generics.GenericAPIView):
    """POST /api/v1/auth/logout/ — blacklists refresh token"""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            token = RefreshToken(request.data['refresh'])
            token.blacklist()
            return Response({'detail': 'Logged out successfully.'})
        except Exception:
            return Response({'detail': 'Invalid token.'}, status=status.HTTP_400_BAD_REQUEST)


class RequestEmailVerificationOTPView(generics.GenericAPIView):
    """POST /api/v1/auth/verify-email/request/"""
    serializer_class = EmailSerializer
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = User.objects.normalize_email(serializer.validated_data['email'])
        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            return Response({'detail': 'If this email exists, an OTP has been sent.'})

        if user.is_email_verified:
            return Response({'detail': 'Email is already verified.'})

        create_and_send_otp(user, EmailOTP.Purpose.EMAIL_VERIFICATION)
        return Response({'detail': 'Verification OTP sent.'})


class VerifyEmailOTPView(generics.GenericAPIView):
    """POST /api/v1/auth/verify-email/"""
    serializer_class = VerifyEmailOTPSerializer
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = User.objects.normalize_email(serializer.validated_data['email'])
        code = serializer.validated_data['otp']

        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            return Response({'detail': 'Invalid OTP.'}, status=status.HTTP_400_BAD_REQUEST)

        otp, error = validate_otp(user, EmailOTP.Purpose.EMAIL_VERIFICATION, code)
        if error:
            return Response({'detail': error}, status=status.HTTP_400_BAD_REQUEST)

        user.is_email_verified = True
        user.save(update_fields=['is_email_verified'])
        otp.consumed_at = timezone.now()
        otp.save(update_fields=['consumed_at'])

        return Response(token_payload_for_user(user))


class RequestPasswordResetOTPView(generics.GenericAPIView):
    """POST /api/v1/auth/password-reset/request/"""
    serializer_class = EmailSerializer
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = User.objects.normalize_email(serializer.validated_data['email'])
        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            return Response({'detail': 'If this email exists, a reset OTP has been sent.'})

        create_and_send_otp(user, EmailOTP.Purpose.PASSWORD_RESET)
        return Response({'detail': 'Password reset OTP sent.'})


class ConfirmPasswordResetOTPView(generics.GenericAPIView):
    """POST /api/v1/auth/password-reset/"""
    serializer_class = PasswordResetConfirmSerializer
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = User.objects.normalize_email(serializer.validated_data['email'])
        code = serializer.validated_data['otp']

        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            return Response({'detail': 'Invalid OTP.'}, status=status.HTTP_400_BAD_REQUEST)

        otp, error = validate_otp(user, EmailOTP.Purpose.PASSWORD_RESET, code)
        if error:
            return Response({'detail': error}, status=status.HTTP_400_BAD_REQUEST)

        user.set_password(serializer.validated_data['password'])
        user.is_email_verified = True
        user.save(update_fields=['password', 'is_email_verified'])
        otp.consumed_at = timezone.now()
        otp.save(update_fields=['consumed_at'])

        return Response({'detail': 'Password updated successfully. You can sign in now.'})
