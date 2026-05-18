import logging
import firebase_admin
from firebase_admin import credentials, messaging
from django.conf import settings

logger = logging.getLogger(__name__)

# Initialize Firebase once
_firebase_initialized = False

def _init_firebase():
    global _firebase_initialized
    if not _firebase_initialized:
        try:
            cred = credentials.Certificate(settings.FIREBASE_CREDENTIALS_PATH)
            firebase_admin.initialize_app(cred)
            _firebase_initialized = True
        except Exception as e:
            logger.error('Firebase init failed: %s', e)


class PushNotificationService:

    @staticmethod
    def send_to_user(user, title: str, body: str, data: dict = None):
        """Send a push notification to all of a user's registered FCM tokens."""
        _init_firebase()

        tokens = list(
            DeviceToken.objects.filter(user=user, is_active=True).values_list('token', flat=True)
        )
        if not tokens:
            logger.debug('No tokens for user %s', user.email)
            return

        for token in tokens:
            try:
                message = messaging.Message(
                    notification=messaging.Notification(title=title, body=body),
                    data={k: str(v) for k, v in (data or {}).items()},
                    token=token,
                )
                messaging.send(message)
                logger.info('Notification sent to %s', token[:20])
            except messaging.UnregisteredError:
                # Token no longer valid — deactivate it
                DeviceToken.objects.filter(token=token).update(is_active=False)
            except Exception as exc:
                logger.exception('Push notification failed: %s', exc)

    @staticmethod
    def send_multicast(tokens: list, title: str, body: str, data: dict = None):
        """Batch send to multiple tokens."""
        _init_firebase()
        if not tokens:
            return

        message = messaging.MulticastMessage(
            notification=messaging.Notification(title=title, body=body),
            data={k: str(v) for k, v in (data or {}).items()},
            tokens=tokens,
        )
        response = messaging.send_each_for_multicast(message)
        logger.info('Multicast: %d success, %d fail', response.success_count, response.failure_count)
        return response


# Import here to avoid circular (service is used by model's related_name)
from .models import DeviceToken
