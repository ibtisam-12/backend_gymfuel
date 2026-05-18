from datetime import date

from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView
from django.db.models import Sum

from .models import MealLog
from .serializers import MealLogSerializer, SaveAIMealSerializer, DailySummarySerializer


class MealLogListCreateView(generics.ListCreateAPIView):
    """GET/POST /api/v1/meals/"""
    serializer_class   = MealLogSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = MealLog.objects.filter(user=self.request.user)
        # Optional date filter: ?date=2024-01-15
        filter_date = self.request.query_params.get('date')
        if filter_date:
            qs = qs.filter(logged_at__date=filter_date)
        return qs


class MealLogDetailView(generics.RetrieveUpdateDestroyAPIView):
    """GET/PATCH/DELETE /api/v1/meals/<id>/"""
    serializer_class   = MealLogSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return MealLog.objects.filter(user=self.request.user)


class SaveAIMealView(APIView):
    """
    POST /api/v1/meals/save-ai/
    Quickly saves an AI-suggested meal from the chat response JSON.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = SaveAIMealSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        ai_data = serializer.validated_data['ai_data']
        macros  = ai_data.get('macros', {})

        meal = MealLog.objects.create(
            user            = request.user,
            meal_name       = ai_data['meal_name'],
            protein_g       = macros.get('protein_g', 0),
            carbs_g         = macros.get('carbs_g', 0),
            fats_g          = macros.get('fats_g', 0),
            calories        = macros.get('calories', 0),
            cost_pkr        = ai_data.get('total_cost_pkr', 0),
            is_ai_suggested = True,
            ai_snapshot     = ai_data,
        )
        return Response(MealLogSerializer(meal).data, status=status.HTTP_201_CREATED)


class DailySummaryView(APIView):
    """GET /api/v1/meals/summary/  — today's totals vs TDEE"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        target_date = request.query_params.get('date', str(date.today()))

        logs = MealLog.objects.filter(user=request.user, logged_at__date=target_date)
        agg  = logs.aggregate(
            total_calories  = Sum('calories'),
            total_protein_g = Sum('protein_g'),
            total_carbs_g   = Sum('carbs_g'),
            total_fats_g    = Sum('fats_g'),
            total_cost_pkr  = Sum('cost_pkr'),
        )

        tdee = getattr(getattr(request.user, 'profile', None), 'tdee', 2000) or 2000
        total_cals = agg['total_calories'] or 0

        data = {
            'date':               target_date,
            'total_calories':     total_cals,
            'total_protein_g':    agg['total_protein_g'] or 0,
            'total_carbs_g':      agg['total_carbs_g'] or 0,
            'total_fats_g':       agg['total_fats_g'] or 0,
            'total_cost_pkr':     agg['total_cost_pkr'] or 0,
            'meal_count':         logs.count(),
            'remaining_calories': max(0, tdee - total_cals),
        }
        return Response(DailySummarySerializer(data).data)
