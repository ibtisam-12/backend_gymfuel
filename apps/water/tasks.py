import logging
from celery import shared_task
from django.contrib.auth import get_user_model

logger = logging.getLogger(__name__)
User = get_user_model()


@shared_task(bind=True, max_retries=3)
def send_water_reminder(self, user_id: int):
    """
    Celery task: send a push notification reminding the user to drink water.
    Scheduled per-user via Celery Beat based on their ReminderSettings interval.
    """
    try:
        from apps.notifications.services import PushNotificationService
        user = User.objects.get(id=user_id)

        settings_obj = getattr(user, 'reminder_settings', None)
        if not settings_obj or not settings_obj.notifications_enabled:
            return f'Notifications disabled for user {user_id}'

        PushNotificationService.send_to_user(
            user=user,
            title='💧 Time to Hydrate!',
            body='You haven\'t logged water in a while. Stay on track with your daily goal!',
            data={'type': 'water_reminder'},
        )
        logger.info('Water reminder sent to user %s', user_id)
        return f'Water reminder sent to {user.email}'

    except User.DoesNotExist:
        logger.warning('User %s not found for water reminder', user_id)
    except Exception as exc:
        logger.exception('Water reminder failed for user %s: %s', user_id, exc)
        raise self.retry(exc=exc, countdown=60)


@shared_task
def send_meal_reminder(user_id: int, meal_label: str = 'meal'):
    """Remind the user to log their meal."""
    try:
        from apps.notifications.services import PushNotificationService
        user = User.objects.get(id=user_id)

        settings_obj = getattr(user, 'reminder_settings', None)
        if not settings_obj or not settings_obj.notifications_enabled:
            return

        PushNotificationService.send_to_user(
            user=user,
            title=f'🍽️ {meal_label.capitalize()} Time!',
            body='Don\'t forget to log your meal and get a GymFuel AI recommendation.',
            data={'type': 'meal_reminder'},
        )
    except Exception as exc:
        logger.exception('Meal reminder error: %s', exc)
