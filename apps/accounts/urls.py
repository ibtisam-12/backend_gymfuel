from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from .views import (
    RegisterView,
    MeView,
    LogoutView,
    EmailTokenObtainPairView,
    RequestEmailVerificationOTPView,
    VerifyEmailOTPView,
    RequestPasswordResetOTPView,
    ConfirmPasswordResetOTPView,
)

urlpatterns = [
    path('register/', RegisterView.as_view(),       name='auth-register'),
    path('login/',    EmailTokenObtainPairView.as_view(), name='auth-login'),
    path('refresh/',  TokenRefreshView.as_view(),    name='auth-refresh'),
    path('logout/',   LogoutView.as_view(),           name='auth-logout'),
    path('me/',       MeView.as_view(),               name='auth-me'),
    path('verify-email/request/', RequestEmailVerificationOTPView.as_view(), name='auth-verify-email-request'),
    path('verify-email/', VerifyEmailOTPView.as_view(), name='auth-verify-email'),
    path('password-reset/request/', RequestPasswordResetOTPView.as_view(), name='auth-password-reset-request'),
    path('password-reset/', ConfirmPasswordResetOTPView.as_view(), name='auth-password-reset'),
]
