from django.urls import path
from .views import UserProfileView, CreateProfileView, UpdatePhaseView, PhaseHistoryListView, DashboardSummaryView

urlpatterns = [
    path('',               UserProfileView.as_view(),      name='profile-detail'),
    path('create/',        CreateProfileView.as_view(),    name='profile-create'),
    path('phase/',         UpdatePhaseView.as_view(),      name='profile-phase-update'),
    path('phase/history/', PhaseHistoryListView.as_view(), name='profile-phase-history'),
    path('dashboard/',     DashboardSummaryView.as_view(), name='profile-dashboard'),
]
