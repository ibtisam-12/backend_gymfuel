from django.db import models
from django.conf import settings


class DeviceToken(models.Model):
    PLATFORM_CHOICES = [('android', 'Android (FCM)'), ('ios', 'iOS (APNs via FCM)')]

    user       = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='device_tokens')
    token      = models.TextField(unique=True)
    platform   = models.CharField(max_length=10, choices=PLATFORM_CHOICES)
    is_active  = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'device_tokens'

    def __str__(self):
        return f"{self.user.email} [{self.platform}]"
