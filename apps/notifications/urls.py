from django.urls import path
from .views import (
    RegisterDeviceView, 
    DeregisterDeviceView,
    FCMHealthCheckView,
    SendTestNotificationView,
    ListUserTokensView,
)

urlpatterns = [
    path('device/register/',   RegisterDeviceView.as_view(),   name='device-register'),
    path('device/deregister/', DeregisterDeviceView.as_view(), name='device-deregister'),
    path('health/',            FCMHealthCheckView.as_view(),   name='fcm-health'),
    path('test/',              SendTestNotificationView.as_view(), name='test-notification'),
    path('tokens/',            ListUserTokensView.as_view(),   name='list-tokens'),
]
