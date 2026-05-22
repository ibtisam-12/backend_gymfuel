from datetime import date
import logging

from django.conf import settings
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from .models import ChatSession, ChatMessage
from .serializers import ChatSessionSerializer, ChatInputSerializer, ChatMessageSerializer
from apps.meals.models import MealLog

logger = logging.getLogger(__name__)


def _persist_chat_turn(session, user_message, result):
    """Save user + assistant messages for a completed pipeline result."""
    ChatMessage.objects.create(session=session, role='user', content=user_message)

    if result.get('blocked'):
        assistant_content = result.get('raw', 'Request blocked for your safety.')
    elif result.get('success') and result.get('data'):
        meal_name = result['data'].get('meal_name', 'Meal recommendation')
        cost = result['data'].get('total_cost_pkr', 0)
        assistant_content = f"Here is your meal plan: {meal_name} (approx. PKR {cost})."
    else:
        assistant_content = (
            result.get('raw')
            or result.get('error')
            or 'Unable to generate a meal recommendation.'
        )

    ai_message = ChatMessage.objects.create(
        session=session,
        role='assistant',
        content=assistant_content,
        ai_data=result.get('data'),
    )
    return ai_message


class ChatView(APIView):
    """
    POST /api/v1/ai/chat/
    The main AI recommendation endpoint.
    Accepts a user message, builds personalised context from profile + today's logs,
    returns a structured meal recommendation.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ChatInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user_message = serializer.validated_data['message']
        session_id = serializer.validated_data.get('session_id')

        if not hasattr(request.user, 'profile'):
            return Response(
                {'detail': 'Please complete your health profile first.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        profile = request.user.profile

        if session_id:
            session = ChatSession.objects.filter(id=session_id, user=request.user).first()
            if not session:
                return Response({'detail': 'Session not found.'}, status=status.HTTP_404_NOT_FOUND)
        else:
            session = ChatSession.objects.create(user=request.user)

        # Fast path: code guardrails before loading LangChain / Anthropic (avoids Render 502/timeouts).
        from .services import check_input_guardrails

        guardrail = check_input_guardrails(user_message, profile)
        if not guardrail['allowed']:
            result = {
                'success': False,
                'data': None,
                'raw': guardrail['reason'],
                'error': None,
                'blocked': True,
            }
            ai_message = _persist_chat_turn(session, user_message, result)
            return Response({
                'session_id': session.id,
                'success': result['success'],
                'blocked': True,
                'message': ChatMessageSerializer(ai_message).data,
                'error': result.get('error'),
            }, status=status.HTTP_200_OK)

        if not settings.ANTHROPIC_API_KEY:
            return Response(
                {
                    'detail': 'AI service is not configured. Set ANTHROPIC_API_KEY on the server.',
                    'blocked': False,
                    'success': False,
                },
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        prior_messages = list(session.messages.order_by('created_at'))
        today_logs = MealLog.objects.filter(user=request.user, logged_at__date=date.today())

        try:
            from .services import GymFuelAIPipeline

            pipeline = GymFuelAIPipeline(user_id=request.user.id)
            result = pipeline.get_recommendation(
                user_message,
                profile,
                today_logs,
                session_messages=prior_messages,
            )
        except RuntimeError as exc:
            logger.exception('AI pipeline configuration error for user %s', request.user.id)
            return Response(
                {'detail': str(exc), 'success': False, 'blocked': False},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        except Exception as exc:
            logger.exception('AI pipeline failed for user %s', request.user.id)
            return Response(
                {
                    'detail': 'AI recommendation failed. Please try again in a moment.',
                    'success': False,
                    'blocked': False,
                    'error': str(exc),
                },
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        ai_message = _persist_chat_turn(session, user_message, result)

        return Response({
            'session_id': session.id,
            'success': result['success'],
            'blocked': result.get('blocked', False),
            'message': ChatMessageSerializer(ai_message).data,
            'error': result.get('error'),
        }, status=status.HTTP_200_OK)


class ChatSessionListView(generics.ListAPIView):
    """GET /api/v1/ai/sessions/"""
    serializer_class = ChatSessionSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return ChatSession.objects.filter(user=self.request.user)


class ChatSessionDetailView(generics.RetrieveDestroyAPIView):
    """GET /DELETE /api/v1/ai/sessions/<id>/"""
    serializer_class = ChatSessionSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return ChatSession.objects.filter(user=self.request.user)


class ClearMemoryView(APIView):
    """POST /api/v1/ai/memory/clear/ — wipe in-memory conversation window"""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        from .memory_store import AI_MEMORY_STORE

        AI_MEMORY_STORE.pop(request.user.id, None)
        return Response({'detail': 'Conversation memory cleared.'}, status=status.HTTP_200_OK)


class AIHealthView(APIView):
    """GET /api/v1/ai/health/ — lightweight AI config check (no LLM call)."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response({
            'anthropic_configured': bool(settings.ANTHROPIC_API_KEY),
            'rag_enabled': bool(getattr(settings, 'AI_ENABLE_RAG', False)),
            'model': settings.LLM_MODEL,
        })
