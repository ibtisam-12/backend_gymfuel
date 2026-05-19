# Notifications App - FCM Implementation

## Overview

This Django app handles Firebase Cloud Messaging (FCM) push notifications for the GymFuel mobile application.

## Features

✅ **Device Token Management**
- Register FCM tokens from mobile devices
- Deregister tokens when users log out
- Automatic token deactivation for invalid/expired tokens
- Support for both Android and iOS platforms

✅ **Push Notification Service**
- Send notifications to individual users
- Batch send to multiple devices (multicast)
- Automatic retry and error handling
- Token lifecycle management

✅ **Health Monitoring**
- FCM configuration health check endpoint
- List user's registered tokens
- Test notification endpoint

✅ **Management Commands**
- `test_fcm` - Test FCM setup and send test notifications
- `list_fcm_tokens` - List all registered device tokens

## Models

### DeviceToken

Stores FCM device tokens associated with users.

**Fields:**
- `user` - ForeignKey to User model
- `token` - FCM device token (unique)
- `platform` - Device platform ('android' or 'ios')
- `is_active` - Whether the token is currently valid
- `created_at` - Token registration timestamp
- `updated_at` - Last update timestamp

## API Endpoints

### 1. Register Device Token

Register or update an FCM device token for the authenticated user.

```http
POST /api/v1/notifications/device/register/
Authorization: Bearer <jwt_token>
Content-Type: application/json

{
  "token": "fcm_device_token_string",
  "platform": "android"
}
```

**Response:**
```json
{
  "success": true,
  "message": "Device token registered successfully",
  "data": {
    "id": 1,
    "token": "...",
    "platform": "android",
    "is_active": true,
    "created_at": "2024-01-01T00:00:00Z",
    "updated_at": "2024-01-01T00:00:00Z"
  }
}
```

### 2. Deregister Device Token

Deactivate an FCM device token.

```http
DELETE /api/v1/notifications/device/deregister/
Authorization: Bearer <jwt_token>
Content-Type: application/json

{
  "token": "fcm_device_token_string"
}
```

### 3. Health Check

Check FCM backend configuration status.

```http
GET /api/v1/notifications/health/
Authorization: Bearer <jwt_token>
```

**Response:**
```json
{
  "success": true,
  "data": {
    "firebase_configured": true,
    "credentials_file_exists": true,
    "credentials_path": "firebase_credentials.json",
    "resolved_credentials_path": "/full/path/to/firebase_credentials.json",
    "user_tokens_count": 2,
    "active_tokens_count": 2,
    "healthy": true
  }
}
```

### 4. Send Test Notification

Send a test push notification to the authenticated user's devices.

```http
POST /api/v1/notifications/test/
Authorization: Bearer <jwt_token>
Content-Type: application/json

{
  "title": "Test Title",
  "body": "Test Body"
}
```

### 5. List User Tokens

List all FCM tokens registered for the authenticated user.

```http
GET /api/v1/notifications/tokens/
Authorization: Bearer <jwt_token>
```

## Services

### PushNotificationService

Main service class for sending push notifications.

#### Methods

**`send_to_user(user, title, body, data=None)`**

Send a notification to all active devices of a specific user.

```python
from apps.notifications.services import PushNotificationService

result = PushNotificationService.send_to_user(
    user=user_instance,
    title='💧 Time to Hydrate!',
    body='You haven\'t logged water in a while.',
    data={'type': 'water_reminder', 'goal_ml': 2000}
)

# Returns:
# {
#     'success': True,
#     'message': 'Sent to 2/2 devices',
#     'sent': 2,
#     'failed': 0,
#     'total': 2
# }
```

**`send_multicast(tokens, title, body, data=None)`**

Batch send to multiple tokens (more efficient for large numbers).

```python
tokens = ['token1', 'token2', 'token3']
response = PushNotificationService.send_multicast(
    tokens=tokens,
    title='Daily Reminder',
    body='Don\'t forget to log your meals!',
    data={'type': 'meal_reminder'}
)
```

## Management Commands

### Test FCM Setup

Test Firebase configuration and send test notifications.

```bash
# Check configuration only
python manage.py test_fcm --check-only

# Send test notification to specific user
python manage.py test_fcm --user-email user@example.com
python manage.py test_fcm --user-id 1
```

### List FCM Tokens

List all registered device tokens.

```bash
# List all tokens
python manage.py list_fcm_tokens

# List only active tokens
python manage.py list_fcm_tokens --active-only

# Filter by user
python manage.py list_fcm_tokens --user-email user@example.com
python manage.py list_fcm_tokens --user-id 1
```

## Integration Examples

### Celery Task Integration

```python
from celery import shared_task
from apps.notifications.services import PushNotificationService
from django.contrib.auth import get_user_model

User = get_user_model()

@shared_task
def send_water_reminder(user_id: int):
    """Send water reminder notification."""
    try:
        user = User.objects.get(id=user_id)
        
        result = PushNotificationService.send_to_user(
            user=user,
            title='💧 Time to Hydrate!',
            body='You haven\'t logged water in a while. Stay on track!',
            data={'type': 'water_reminder'}
        )
        
        return f'Notification sent: {result["message"]}'
    except User.DoesNotExist:
        return f'User {user_id} not found'
```

### View Integration

```python
from rest_framework.views import APIView
from rest_framework.response import Response
from apps.notifications.services import PushNotificationService

class SendCustomNotificationView(APIView):
    def post(self, request):
        result = PushNotificationService.send_to_user(
            user=request.user,
            title=request.data.get('title'),
            body=request.data.get('body'),
            data=request.data.get('data', {})
        )
        
        return Response(result)
```

## Configuration

### Environment Variables

```env
# Firebase Admin SDK credentials file path
FIREBASE_CREDENTIALS_PATH=firebase_credentials.json
```

### Settings

```python
# gymfuel/settings/base.py
FIREBASE_CREDENTIALS_PATH = config('FIREBASE_CREDENTIALS_PATH', default='firebase_credentials.json')
```

## Setup Instructions

1. **Obtain Firebase Credentials**
   - Go to Firebase Console → Project Settings → Service Accounts
   - Click "Generate New Private Key"
   - Save as `firebase_credentials.json` in backend root

2. **Install Dependencies**
   ```bash
   pip install firebase-admin==6.5.0
   ```

3. **Run Migrations**
   ```bash
   python manage.py migrate
   ```

4. **Test Configuration**
   ```bash
   python manage.py test_fcm --check-only
   ```

## Token Generation Flow

**Important:** FCM tokens are generated CLIENT-SIDE by the Firebase SDK in the mobile app, NOT by the backend.

1. Mobile app initializes Firebase SDK
2. Firebase SDK requests token from Firebase servers
3. Token is returned to mobile app
4. Mobile app sends token to backend via `/device/register/` endpoint
5. Backend stores token in `DeviceToken` model
6. Backend uses token to send notifications via Firebase Admin SDK

## Error Handling

The service automatically handles common FCM errors:

- **UnregisteredError**: Token is no longer valid → Automatically deactivated
- **InvalidArgumentError**: Invalid token format → Logged and skipped
- **General exceptions**: Logged with full traceback

## Logging

All notification operations are logged:

```python
import logging
logger = logging.getLogger(__name__)

# Logs include:
# - Token registration/deregistration
# - Notification send success/failure
# - Firebase initialization status
# - Token deactivation events
```

## Testing

### Unit Tests

```python
from django.test import TestCase
from apps.notifications.services import PushNotificationService
from apps.notifications.models import DeviceToken

class FCMTestCase(TestCase):
    def test_token_registration(self):
        # Test token registration logic
        pass
    
    def test_send_notification(self):
        # Test notification sending
        pass
```

### Manual Testing

1. Register a device token via API
2. Check health endpoint
3. Send test notification
4. Verify notification appears on device

## Troubleshooting

### Issue: Firebase init failed

**Cause:** Missing or invalid credentials file

**Solution:**
```bash
# Check if file exists
ls firebase_credentials.json

# Verify path in .env
cat .env | grep FIREBASE_CREDENTIALS_PATH

# Test configuration
python manage.py test_fcm --check-only
```

### Issue: No active tokens for user

**Cause:** User hasn't logged in to mobile app

**Solution:**
- User must log in to mobile app to register device token
- Check token registration: `python manage.py list_fcm_tokens --user-email user@example.com`

### Issue: Notifications not received

**Possible causes:**
1. Token is inactive → Check `is_active` field
2. Firebase credentials invalid → Run health check
3. Device has notifications disabled → Check device settings
4. Network issues → Check Firebase console logs

## Security

- All endpoints require JWT authentication
- Users can only manage their own tokens
- Tokens are stored securely in database
- Firebase credentials must be kept secret (in `.gitignore`)

## Performance

- Batch sending via `send_multicast()` for multiple recipients
- Automatic token cleanup for invalid tokens
- Database indexes on `user` and `is_active` fields
- Efficient token lookup with `values_list('token', flat=True)`

## Future Enhancements

- [ ] Topic-based messaging for broadcast notifications
- [ ] Notification templates system
- [ ] Notification history/audit log
- [ ] User notification preferences
- [ ] Rich notifications with images
- [ ] Deep linking support
- [ ] A/B testing for notification content
- [ ] Analytics and delivery tracking

## References

- [Firebase Cloud Messaging Documentation](https://firebase.google.com/docs/cloud-messaging)
- [Firebase Admin SDK Python](https://firebase.google.com/docs/admin/setup)
- [FCM HTTP v1 API](https://firebase.google.com/docs/reference/fcm/rest/v1/projects.messages)
