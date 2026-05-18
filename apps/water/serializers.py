from rest_framework import serializers
from .models import WaterLog, ReminderSettings


class WaterLogSerializer(serializers.ModelSerializer):
    class Meta:
        model  = WaterLog
        fields = ('id', 'amount_ml', 'logged_at')
        read_only_fields = ('id', 'logged_at')

    def create(self, validated_data):
        validated_data['user'] = self.context['request'].user
        return super().create(validated_data)


class ReminderSettingsSerializer(serializers.ModelSerializer):
    class Meta:
        model  = ReminderSettings
        fields = ('water_reminder_interval_hours', 'meal_reminder_times', 'notifications_enabled', 'updated_at')
        read_only_fields = ('updated_at',)


class WaterDailySummarySerializer(serializers.Serializer):
    date           = serializers.DateField()
    total_ml       = serializers.IntegerField()
    goal_ml        = serializers.IntegerField()
    percentage     = serializers.FloatField()
    logs_count     = serializers.IntegerField()
