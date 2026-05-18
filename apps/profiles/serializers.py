from rest_framework import serializers
from .models import UserProfile, PhaseHistory


class UserProfileSerializer(serializers.ModelSerializer):
    bmi              = serializers.FloatField(read_only=True)
    tdee             = serializers.FloatField(read_only=True)
    daily_budget_pkr = serializers.IntegerField(read_only=True)
    per_meal_budget_pkr = serializers.IntegerField(read_only=True)

    class Meta:
        model  = UserProfile
        fields = '__all__'
        read_only_fields = ('user', 'bmi', 'tdee', 'created_at', 'updated_at')

    def create(self, validated_data):
        validated_data['user'] = self.context['request'].user
        profile = super().create(validated_data)
        PhaseHistory.objects.create(user=profile.user, phase=profile.fitness_phase)
        return profile


class PhaseHistorySerializer(serializers.ModelSerializer):
    class Meta:
        model  = PhaseHistory
        fields = ('id', 'phase', 'started_at', 'ended_at')
        read_only_fields = ('id', 'started_at')
