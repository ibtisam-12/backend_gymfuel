from django.urls import path
from .views import MealLogListCreateView, MealLogDetailView, SaveAIMealView, DailySummaryView

urlpatterns = [
    path('',           MealLogListCreateView.as_view(), name='meal-list-create'),
    path('<int:pk>/',  MealLogDetailView.as_view(),     name='meal-detail'),
    path('save-ai/',   SaveAIMealView.as_view(),         name='meal-save-ai'),
    path('summary/',   DailySummaryView.as_view(),       name='meal-summary'),
]
