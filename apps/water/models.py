from django.db import models
from django.conf import settings


class WaterLog(models.Model):
    user      = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='water_logs')
    amount_ml = models.PositiveIntegerField()
    logged_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'water_logs'
        ordering = ['-logged_at']

    def __str__(self):
        return f"{self.user.email} — {self.amount_ml}ml @ {self.logged_at}"


class ReminderSettings(models.Model):
    user                         = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='reminder_settings')
    water_reminder_interval_hours = models.PositiveSmallIntegerField(default=2)
    meal_reminder_times          = models.JSONField(default=list, help_text='e.g. ["08:00","13:00","19:00"]')
    notifications_enabled        = models.BooleanField(default=True)
    updated_at                   = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'reminder_settings'
