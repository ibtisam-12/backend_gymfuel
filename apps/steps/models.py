from django.db import models
from django.conf import settings


class StepLog(models.Model):
    SOURCE_CHOICES = [
        ('healthkit',  'Apple HealthKit'),
        ('googlefit',  'Google Fit'),
        ('manual',     'Manual Entry'),
    ]

    user       = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='step_logs')
    step_count = models.PositiveIntegerField()
    date       = models.DateField()
    source     = models.CharField(max_length=15, choices=SOURCE_CHOICES, default='manual')
    logged_at  = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table        = 'step_logs'
        unique_together = ('user', 'date', 'source')
        ordering        = ['-date']

    def __str__(self):
        return f"{self.user.email} — {self.step_count} steps on {self.date}"
