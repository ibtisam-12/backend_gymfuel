from rest_framework import serializers
from .models import StepLog


class StepLogSerializer(serializers.ModelSerializer):
    class Meta:
        model  = StepLog
        fields = ('id', 'step_count', 'date', 'source', 'logged_at')
        read_only_fields = ('id', 'logged_at')

    def create(self, validated_data):
        validated_data['user'] = self.context['request'].user
        # Upsert: if entry exists for this date+source, update step count
        obj, created = StepLog.objects.update_or_create(
            user   = validated_data['user'],
            date   = validated_data['date'],
            source = validated_data.get('source', 'manual'),
            defaults={'step_count': validated_data['step_count']},
        )
        return obj
