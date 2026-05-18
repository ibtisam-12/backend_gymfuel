from datetime import date

from rest_framework import generics
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from .models import StepLog
from .serializers import StepLogSerializer


class StepLogListCreateView(generics.ListCreateAPIView):
    """GET/POST /api/v1/steps/"""
    serializer_class   = StepLogSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = StepLog.objects.filter(user=self.request.user)
        filter_date = self.request.query_params.get('date')
        if filter_date:
            qs = qs.filter(date=filter_date)
        return qs


class TodayStepsView(APIView):
    """GET /api/v1/steps/today/ — quick dashboard widget"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        today = date.today()
        logs  = StepLog.objects.filter(user=request.user, date=today)

        # Sum across all sources (e.g. HealthKit + manual)
        total = sum(log.step_count for log in logs)
        DAILY_GOAL = 10000

        return Response({
            'date':        str(today),
            'total_steps': total,
            'goal':        DAILY_GOAL,
            'percentage':  round((total / DAILY_GOAL) * 100, 1),
            'sources':     StepLogSerializer(logs, many=True).data,
        })
