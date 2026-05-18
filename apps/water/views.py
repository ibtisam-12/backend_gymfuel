from datetime import date

from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView
from django.db.models import Sum

from .models import WaterLog, ReminderSettings
from .serializers import WaterLogSerializer, ReminderSettingsSerializer, WaterDailySummarySerializer


class WaterLogListCreateView(generics.ListCreateAPIView):
    """GET/POST /api/v1/water/"""
    serializer_class   = WaterLogSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = WaterLog.objects.filter(user=self.request.user)
        filter_date = self.request.query_params.get('date')
        if filter_date:
            qs = qs.filter(logged_at__date=filter_date)
        return qs


class WaterLogDeleteView(generics.DestroyAPIView):
    """DELETE /api/v1/water/<id>/"""
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return WaterLog.objects.filter(user=self.request.user)


class WaterDailySummaryView(APIView):
    """GET /api/v1/water/summary/"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        target_date = request.query_params.get('date', str(date.today()))

        logs    = WaterLog.objects.filter(user=request.user, logged_at__date=target_date)
        total   = logs.aggregate(total=Sum('amount_ml'))['total'] or 0

        # Auto-calculate goal: 35ml/kg, min 2000ml
        profile  = getattr(request.user, 'profile', None)
        weight   = profile.weight_kg if profile else 70
        goal     = max(2000, int(weight * 35))
        pct      = round((total / goal) * 100, 1)

        data = {
            'date':       target_date,
            'total_ml':   total,
            'goal_ml':    goal,
            'percentage': pct,
            'logs_count': logs.count(),
        }
        return Response(WaterDailySummarySerializer(data).data)


class ReminderSettingsView(generics.RetrieveUpdateAPIView):
    """GET/PATCH /api/v1/water/reminder-settings/"""
    serializer_class   = ReminderSettingsSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        obj, _ = ReminderSettings.objects.get_or_create(user=self.request.user)
        return obj
