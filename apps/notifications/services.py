import logging
import os
import json
from django.conf import settings

logger = logging.getLogger(__name__)

# Initialize Firebase once
_firebase_initialized = False


def _init_firebase():
    """
    Initialize Firebase Admin SDK with service account credentials.
    Supports raw JSON configuration from environment variables or file path fallback.
    """
    global _firebase_initialized
    if not _firebase_initialized:
        try:
            # Lazy import to avoid blocking module load
            import firebase_admin
            from firebase_admin import credentials
            
            # 1. Attempt initialization using environment variable JSON (for cloud deploy)
            firebase_creds_json = os.environ.get('FIREBASE_CREDENTIALS_JSON')
            if firebase_creds_json:
                try:
                    cred_dict = json.loads(firebase_creds_json)
                    cred = credentials.Certificate(cred_dict)
                    firebase_admin.initialize_app(cred)
                    _firebase_initialized = True
                    logger.info('Firebase Admin SDK initialized successfully from environment variable JSON')
                    return
                except Exception as e:
                    logger.error(f'Firebase environment JSON parsing failed: {e}. Falling back to file.')

            # 2. Fall back to standard credentials file path
            creds_path = settings.FIREBASE_CREDENTIALS_PATH
            
            # Handle relative paths
            if not os.path.isabs(creds_path):
                creds_path = os.path.join(settings.BASE_DIR, creds_path)
            
            if not os.path.exists(creds_path):
                logger.error(f'Firebase credentials file not found at: {creds_path}')
                raise FileNotFoundError(f'Firebase credentials not found: {creds_path}')
            
            cred = credentials.Certificate(creds_path)
            firebase_admin.initialize_app(cred)
            _firebase_initialized = True
            logger.info('Firebase Admin SDK initialized successfully from credentials file')
        except Exception as e:
            logger.error(f'Firebase initialization failed: {e}')
            raise


def get_firebase_configuration_status():
    """
    Return fast Firebase configuration status for health checks.

    This intentionally avoids importing or initializing Firebase Admin so the
    health endpoint cannot block on optional SDK startup work.
    """
    firebase_creds_json = os.environ.get('FIREBASE_CREDENTIALS_JSON', '')
    env_json_present = bool(firebase_creds_json.strip())
    env_json_valid = False
    env_json_error = None

    if env_json_present:
        try:
            json.loads(firebase_creds_json)
            env_json_valid = True
        except Exception as exc:
            env_json_error = str(exc)

    creds_path = settings.FIREBASE_CREDENTIALS_PATH
    if not os.path.isabs(creds_path):
        creds_path = os.path.join(settings.BASE_DIR, creds_path)

    file_exists = os.path.exists(creds_path)

    return {
        'firebase_initialized': _firebase_initialized,
        'firebase_configured': env_json_valid or file_exists,
        'credentials_file_exists': file_exists,
        'credentials_path': settings.FIREBASE_CREDENTIALS_PATH,
        'resolved_credentials_path': creds_path,
        'credentials_env_present': env_json_present,
        'credentials_env_valid': env_json_valid,
        'credentials_env_error': env_json_error,
    }


class PushNotificationService:
    """
    Service for sending push notifications via Firebase Cloud Messaging (FCM).
    
    Note: FCM tokens are generated on the client side (mobile app) using the 
    Firebase SDK. The backend receives these tokens via the device registration 
    endpoint and uses them to send notifications.
    """

    @staticmethod
    def send_to_user(user, title: str, body: str, data: dict = None):
        """
        Send a push notification to all of a user's registered FCM tokens.
        
        Args:
            user: Django User instance
            title: Notification title
            body: Notification body text
            data: Optional dictionary of custom data to include
            
        Returns:
            dict: Summary of sent notifications with success/failure counts
        """
        _init_firebase()
        
        # Lazy import messaging after Firebase is initialized
        from firebase_admin import messaging

        tokens = list(
            DeviceToken.objects.filter(user=user, is_active=True).values_list('token', flat=True)
        )
        
        if not tokens:
            logger.debug(f'No active tokens for user {user.email}')
            return {
                'success': False,
                'message': 'No active device tokens found',
                'sent': 0,
                'failed': 0
            }

        sent_count = 0
        failed_count = 0
        
        for token in tokens:
            try:
                message = messaging.Message(
                    notification=messaging.Notification(title=title, body=body),
                    data={k: str(v) for k, v in (data or {}).items()},
                    token=token,
                )
                response = messaging.send(message)
                logger.info(f'Notification sent successfully | Message ID: {response}')
                logger.info(f'Complete FCM Token: {token}')
                sent_count += 1
                
            except messaging.UnregisteredError:
                # Token no longer valid — deactivate it
                logger.warning(f'Token {token[:20]}... is unregistered, deactivating')
                DeviceToken.objects.filter(token=token).update(is_active=False)
                failed_count += 1
                
            except messaging.InvalidArgumentError as e:
                logger.error(f'Invalid argument for token {token[:20]}...: {e}')
                failed_count += 1
                
            except Exception as exc:
                logger.exception(f'Push notification failed for token {token[:20]}...: {exc}')
                failed_count += 1

        return {
            'success': sent_count > 0,
            'message': f'Sent to {sent_count}/{len(tokens)} devices',
            'sent': sent_count,
            'failed': failed_count,
            'total': len(tokens)
        }

    @staticmethod
    def send_multicast(tokens: list, title: str, body: str, data: dict = None):
        """
        Batch send to multiple tokens (more efficient for large numbers).
        
        Args:
            tokens: List of FCM token strings
            title: Notification title
            body: Notification body text
            data: Optional dictionary of custom data
            
        Returns:
            BatchResponse: Firebase batch response object
        """
        _init_firebase()
        
        # Lazy import messaging after Firebase is initialized
        from firebase_admin import messaging
        
        if not tokens:
            logger.warning('send_multicast called with empty token list')
            return None

        try:
            message = messaging.MulticastMessage(
                notification=messaging.Notification(title=title, body=body),
                data={k: str(v) for k, v in (data or {}).items()},
                tokens=tokens,
            )
            response = messaging.send_each_for_multicast(message)
            logger.info(f'Multicast: {response.success_count} success, {response.failure_count} fail')
            
            # Handle failed tokens
            if response.failure_count > 0:
                failed_tokens = [
                    tokens[idx] for idx, resp in enumerate(response.responses) 
                    if not resp.success
                ]
                logger.warning(f'Failed tokens: {failed_tokens}')
                
            return response
            
        except Exception as e:
            logger.exception(f'Multicast send failed: {e}')
            raise


# Import here to avoid circular dependency (service is used by model's related_name)
from .models import DeviceToken
