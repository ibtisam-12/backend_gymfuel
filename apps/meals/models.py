from django.db import models
from django.conf import settings


class MealLog(models.Model):
    user         = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='meal_logs')
    meal_name    = models.CharField(max_length=200)
    protein_g    = models.FloatField(default=0)
    carbs_g      = models.FloatField(default=0)
    fats_g       = models.FloatField(default=0)
    calories     = models.FloatField(default=0)
    cost_pkr     = models.FloatField(default=0)
    is_ai_suggested = models.BooleanField(default=False)
    # Full AI-generated data snapshot (ingredients, instructions, etc.)
    ai_snapshot  = models.JSONField(null=True, blank=True)
    logged_at    = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'meal_logs'
        ordering = ['-logged_at']

    def __str__(self):
        return f"{self.user.email} — {self.meal_name} ({self.logged_at.date()})"
