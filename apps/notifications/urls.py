from django.urls import path
from .views import RegisterDeviceView, DeregisterDeviceView

urlpatterns = [
    path('device/register/',   RegisterDeviceView.as_view(),   name='device-register'),
    path('device/deregister/', DeregisterDeviceView.as_view(), name='device-deregister'),
]
