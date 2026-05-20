from rest_framework import serializers
from .models import StepLog


class StepLogSerializer(serializers.ModelSerializer):
    class Meta:
        model  = StepLog
        fields = ('id', 'step_count', 'date', 'source', 'logged_at')
        read_only_fields = ('id', 'logged_at')

    def create(self, validated_data):
        validated_data['user'] = self.context['request'].user
        user = validated_data['user']
        date = validated_data['date']
        source = validated_data.get('source', 'manual')
        new_steps = validated_data['step_count']
        
        # Check if entry exists for this date+source
        try:
            obj = StepLog.objects.get(user=user, date=date, source=source)
            # Add new steps to existing count
            obj.step_count += new_steps
            obj.save()
        except StepLog.DoesNotExist:
            # Create new entry
            obj = StepLog.objects.create(
                user=user,
                date=date,
                source=source,
                step_count=new_steps
            )
        
        return obj
