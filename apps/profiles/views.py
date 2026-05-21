from datetime import date
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import NotFound
from django.utils import timezone

from django.db.models import Sum

from .models import UserProfile, PhaseHistory, FitnessPhase
from .serializers import UserProfileSerializer, PhaseHistorySerializer
from apps.water.models import WaterLog
from apps.meals.models import MealLog
from apps.steps.models import StepLog


class UserProfileView(generics.RetrieveUpdateAPIView):
    """GET / PUT / PATCH  /api/v1/profile/"""
    serializer_class   = UserProfileSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        try:
            return UserProfile.objects.get(user=self.request.user)
        except UserProfile.DoesNotExist:
            raise NotFound('Profile not created yet.')


class CreateProfileView(generics.CreateAPIView):
    """POST /api/v1/profile/create/ — first-time onboarding"""
    serializer_class   = UserProfileSerializer
    permission_classes = [IsAuthenticated]

    def create(self, request, *args, **kwargs):
        # Prevent duplicates
        if UserProfile.objects.filter(user=request.user).exists():
            return Response({'detail': 'Profile already exists. Use PATCH to update.'}, status=status.HTTP_400_BAD_REQUEST)
        return super().create(request, *args, **kwargs)


class UpdatePhaseView(generics.GenericAPIView):
    """POST /api/v1/profile/phase/  — change fitness phase and log history"""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        phase = request.data.get('phase')
        if phase not in FitnessPhase.values:
            return Response({'detail': f'Invalid phase. Choices: {FitnessPhase.values}'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            profile = UserProfile.objects.get(user=request.user)
        except UserProfile.DoesNotExist:
            return Response({'detail': 'Profile not found. Complete onboarding first.'}, status=status.HTTP_404_NOT_FOUND)

        # Close previous phase history entry
        PhaseHistory.objects.filter(user=request.user, ended_at__isnull=True).update(ended_at=timezone.now())

        # Update profile phase
        old_phase = profile.fitness_phase
        profile.fitness_phase = phase
        profile.save()

        # Open new history entry
        PhaseHistory.objects.create(user=request.user, phase=phase)

        return Response({
            'previous_phase': old_phase,
            'current_phase':  phase,
            'message': 'Phase updated successfully.',
        })


class PhaseHistoryListView(generics.ListAPIView):
    """GET /api/v1/profile/phase/history/"""
    serializer_class   = PhaseHistorySerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return PhaseHistory.objects.filter(user=self.request.user)


class DashboardSummaryView(generics.GenericAPIView):
    """GET /api/v1/profile/dashboard/ — Aggregated data for home screen"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        today = date.today()
        user = request.user
        
        # 1. Profile Data
        profile = getattr(user, 'profile', None)
        if not profile:
            return Response({'detail': 'Profile not created yet.'}, status=status.HTTP_400_BAD_REQUEST)

        # 2. Water Data
        water_logs = WaterLog.objects.filter(user=user, logged_at__date=today)
        water_total = water_logs.aggregate(total=Sum('amount_ml'))['total'] or 0
        water_goal = max(2000, int(profile.weight_kg * 35)) if profile.weight_kg else 2000

        # 3. Step Data (sum all sources: sensor + manual)
        step_logs = StepLog.objects.filter(user=user, date=today)
        steps_total = sum(log.step_count for log in step_logs)

        # 4. Meal/Calorie Data
        meal_logs = MealLog.objects.filter(user=user, logged_at__date=today)
        calories_consumed = sum(log.calories for log in meal_logs)
        calories_remaining = max(0, int(profile.tdee) - calories_consumed)
        budget_used = sum(log.cost_pkr for log in meal_logs)
        budget_remaining = max(0, int(profile.budget_pkr) - budget_used)

        data = {
            'fitness_phase': profile.fitness_phase,
            'dietary_preference': profile.dietary_preference,
            'tdee_kcal': profile.tdee,
            'budget_pkr': profile.budget_pkr,
            'today': {
                'water_ml': water_total,
                'water_goal_ml': water_goal,
                'steps': steps_total,
                'calories_consumed': calories_consumed,
                'calories_remaining': calories_remaining,
                'budget_used_pkr': budget_used,
                'budget_remaining_pkr': budget_remaining,
            }
        }

        return Response(data, status=status.HTTP_200_OK)
