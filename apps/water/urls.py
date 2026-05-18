from django.urls import path
from .views import WaterLogListCreateView, WaterLogDeleteView, WaterDailySummaryView, ReminderSettingsView

urlpatterns = [
    path('',                   WaterLogListCreateView.as_view(), name='water-list-create'),
    path('<int:pk>/',          WaterLogDeleteView.as_view(),      name='water-delete'),
    path('summary/',           WaterDailySummaryView.as_view(),   name='water-summary'),
    path('reminder-settings/', ReminderSettingsView.as_view(),    name='water-reminder-settings'),
]
