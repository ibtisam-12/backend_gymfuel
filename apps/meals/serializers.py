from rest_framework import serializers
from .models import MealLog


class MealLogSerializer(serializers.ModelSerializer):
    class Meta:
        model  = MealLog
        fields = '__all__'
        read_only_fields = ('user', 'logged_at')

    def create(self, validated_data):
        validated_data['user'] = self.context['request'].user
        return super().create(validated_data)


class SaveAIMealSerializer(serializers.Serializer):
    """Quick-save a meal straight from an AI response JSON."""
    ai_data = serializers.JSONField()

    def validate_ai_data(self, value):
        required = ('meal_name', 'macros', 'total_cost_pkr')
        for key in required:
            if key not in value:
                raise serializers.ValidationError(f'Missing key in ai_data: {key}')
        return value


class DailySummarySerializer(serializers.Serializer):
    date              = serializers.DateField()
    total_calories    = serializers.FloatField()
    total_protein_g   = serializers.FloatField()
    total_carbs_g     = serializers.FloatField()
    total_fats_g      = serializers.FloatField()
    total_cost_pkr    = serializers.FloatField()
    meal_count        = serializers.IntegerField()
    remaining_calories = serializers.FloatField()
