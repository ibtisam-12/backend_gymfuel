from django.urls import path
from .views import (
    AIHealthView,
    ChatView,
    ChatSessionListView,
    ChatSessionDetailView,
    ClearMemoryView,
)

urlpatterns = [
    path('health/',            AIHealthView.as_view(),          name='ai-health'),
    path('chat/',              ChatView.as_view(),              name='ai-chat'),
    path('sessions/',          ChatSessionListView.as_view(),   name='ai-sessions'),
    path('sessions/<int:pk>/', ChatSessionDetailView.as_view(), name='ai-session-detail'),
    path('memory/clear/',      ClearMemoryView.as_view(),       name='ai-memory-clear'),
]
