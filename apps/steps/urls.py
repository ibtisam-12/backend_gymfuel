from django.urls import path
from .views import StepLogListCreateView, TodayStepsView

urlpatterns = [
    path('',       StepLogListCreateView.as_view(), name='step-list-create'),
    path('today/', TodayStepsView.as_view(),         name='steps-today'),
]
