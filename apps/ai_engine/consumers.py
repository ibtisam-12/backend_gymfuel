import json
import logging
from datetime import date
from channels.generic.websocket import AsyncWebsocketConsumer
from apps.profiles.models import UserProfile
from apps.meals.models import MealLog

logger = logging.getLogger(__name__)

class ChatConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.user = self.scope["user"]
        if self.user.is_anonymous:
            await self.close()
        else:
            await self.accept()

    async def disconnect(self, close_code):
        pass

    async def receive(self, text_data):
        data = json.loads(text_data)
        user_message = data.get('message')

        if not user_message:
            return

        # 1. Get profile and logs (Async compatible)
        from asgiref.sync import sync_to_async
        from langchain.callbacks.base import AsyncCallbackHandler
        from .services import GymFuelAIPipeline

        class AIStreamingCallbackHandler(AsyncCallbackHandler):
            def __init__(self, consumer):
                self.consumer = consumer

            async def on_llm_new_token(self, token: str, **kwargs) -> None:
                await self.consumer.send(text_data=json.dumps({
                    'type': 'token',
                    'token': token
                }))
        
        try:
            profile = await sync_to_async(UserProfile.objects.get)(user=self.user)
            today_logs = await sync_to_async(list)(
                MealLog.objects.filter(user=self.user, logged_at__date=date.today())
            )
        except UserProfile.DoesNotExist:
            await self.send(text_data=json.dumps({
                'type': 'error',
                'message': 'Please complete your health profile first.'
            }))
            await self.close()
            return

        # 2. Initialize pipeline
        pipeline = GymFuelAIPipeline(user_id=self.user.id)
        callback_handler = AIStreamingCallbackHandler(self)

        # 3. Stream recommendation
        await self.send(text_data=json.dumps({'type': 'start'}))
        
        await pipeline.stream_recommendation(
            user_message=user_message,
            profile=profile,
            today_meal_logs=today_logs,
            callback_handler=callback_handler
        )
        
        await self.send(text_data=json.dumps({'type': 'end'}))
