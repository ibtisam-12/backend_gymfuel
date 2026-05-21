from datetime import date
import logging

from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from .models import ChatSession, ChatMessage
from .serializers import ChatSessionSerializer, ChatInputSerializer, ChatMessageSerializer
from apps.meals.models import MealLog

logger = logging.getLogger(__name__)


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
        session_id   = serializer.validated_data.get('session_id')

        # Verify profile exists
        if not hasattr(request.user, 'profile'):
            return Response(
                {'detail': 'Please complete your health profile first.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        profile = request.user.profile

        # Get or create chat session
        if session_id:
            session = ChatSession.objects.filter(id=session_id, user=request.user).first()
            if not session:
                return Response({'detail': 'Session not found.'}, status=status.HTTP_404_NOT_FOUND)
        else:
            session = ChatSession.objects.create(user=request.user)

        # Prior messages for conversation memory (before current turn)
        prior_messages = list(session.messages.order_by('created_at'))

        # Fetch today's meal logs for context
        today_logs = MealLog.objects.filter(user=request.user, logged_at__date=date.today())

        # Call LLM pipeline
        from .services import GymFuelAIPipeline
        pipeline = GymFuelAIPipeline(user_id=request.user.id)
        result   = pipeline.get_recommendation(
            user_message,
            profile,
            today_logs,
            session_messages=prior_messages,
        )

        # Save user message after pipeline (so current turn is not duplicated in memory)
        ChatMessage.objects.create(session=session, role='user', content=user_message)

        # Save assistant message with human-readable summary when structured data exists
        if result.get('blocked'):
            assistant_content = result.get('raw', 'Request blocked for your safety.')
        elif result.get('success') and result.get('data'):
            meal_name = result['data'].get('meal_name', 'Meal recommendation')
            cost = result['data'].get('total_cost_pkr', 0)
            assistant_content = f"Here is your meal plan: {meal_name} (approx. PKR {cost})."
        else:
            assistant_content = result.get('raw') or result.get('error') or 'Unable to generate a meal recommendation.'

        ai_message = ChatMessage.objects.create(
            session=session,
            role='assistant',
            content=assistant_content,
            ai_data=result.get('data'),
        )

        return Response({
            'session_id': session.id,
            'success':    result['success'],
            'blocked':    result.get('blocked', False),
            'message':    ChatMessageSerializer(ai_message).data,
            'error':      result.get('error'),
        }, status=status.HTTP_200_OK)


class ChatSessionListView(generics.ListAPIView):
    """GET /api/v1/ai/sessions/"""
    serializer_class   = ChatSessionSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return ChatSession.objects.filter(user=self.request.user)


class ChatSessionDetailView(generics.RetrieveDestroyAPIView):
    """GET /DELETE /api/v1/ai/sessions/<id>/"""
    serializer_class   = ChatSessionSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return ChatSession.objects.filter(user=self.request.user)


class ClearMemoryView(APIView):
    """POST /api/v1/ai/memory/clear/ — wipe in-memory conversation window"""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            from .services import GymFuelAIPipeline
            GymFuelAIPipeline._memory_store.pop(request.user.id, None)
            return Response({'detail': 'Conversation memory cleared.'}, status=status.HTTP_200_OK)
        except Exception as e:
            # Clearing memory should never fail the API if the optional AI stack
            # cannot initialize on a small/free deployment.
            logger.warning(f'Memory clear failed for user {request.user.id}: {str(e)}')
            return Response(
                {'detail': 'Conversation memory cleared (AI stack unavailable).'},
                status=status.HTTP_200_OK
            )
