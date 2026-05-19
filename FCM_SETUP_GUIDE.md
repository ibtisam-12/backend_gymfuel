# Firebase Cloud Messaging (FCM) Setup Guide

## Overview

This guide explains the complete FCM pipeline implementation in GymFuel, including token generation, registration, and push notification delivery.

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                     FCM Pipeline Flow                            │
└─────────────────────────────────────────────────────────────────┘

1. Mobile App (React Native)
   ├─ Firebase SDK generates FCM token (CLIENT-SIDE)
   ├─ Requests notification permissions
   └─ Sends token to backend via API

2. Backend (Django)
   ├─ Receives and stores token in DeviceToken model
   ├─ Associates token with authenticated user
   └─ Uses Firebase Admin SDK to send notifications

3. Firebase Cloud Messaging
   ├─ Receives notification from backend
   └─ Delivers to device using stored token

4. Mobile App receives notification
   ├─ Foreground: Shows in-app toast
   ├─ Background: Shows system notification
   └─ App opened from notification: Handles deep linking
```

## Backend Setup

### 1. Firebase Admin SDK Credentials

**Location:** `firebase_credentials.json` (root of backend project)

**How to obtain:**
1. Go to [Firebase Console](https://console.firebase.google.com/)
2. Select your project (gymfuel-8cb1b)
3. Go to Project Settings → Service Accounts
4. Click "Generate New Private Key"
5. Save the JSON file as `firebase_credentials.json`

**Environment Configuration:**
```env
# .env file
FIREBASE_CREDENTIALS_PATH=firebase_credentials.json
```

### 2. Install Dependencies

```bash
pip install firebase-admin==6.5.0
```

Already included in `requirements.txt`.

### 3. Backend API Endpoints

#### Register Device Token
```http
POST /api/v1/notifications/device/register/
Authorization: Bearer <jwt_token>
Content-Type: application/json

{
  "token": "fcm_device_token_here",
  "platform": "android"  // or "ios"
}

Response:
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

#### Deregister Device Token
```http
DELETE /api/v1/notifications/device/deregister/
Authorization: Bearer <jwt_token>
Content-Type: application/json

{
  "token": "fcm_device_token_here"
}

Response:
{
  "success": true,
  "message": "Device deregistered successfully."
}
```

#### Health Check
```http
GET /api/v1/notifications/health/
Authorization: Bearer <jwt_token>

Response:
{
  "success": true,
  "data": {
    "firebase_configured": true,
    "credentials_file_exists": true,
    "credentials_path": "firebase_credentials.json",
    "resolved_credentials_path": "/path/to/firebase_credentials.json",
    "user_tokens_count": 2,
    "active_tokens_count": 2,
    "healthy": true
  }
}
```

#### Send Test Notification
```http
POST /api/v1/notifications/test/
Authorization: Bearer <jwt_token>
Content-Type: application/json

{
  "title": "Test Title",  // optional
  "body": "Test Body"     // optional
}

Response:
{
  "success": true,
  "message": "Test notification sent to 2 device(s)",
  "tokens_count": 2
}
```

#### List User Tokens
```http
GET /api/v1/notifications/tokens/
Authorization: Bearer <jwt_token>

Response:
{
  "success": true,
  "count": 2,
  "data": [
    {
      "id": 1,
      "token": "...",
      "platform": "android",
      "is_active": true,
      "created_at": "2024-01-01T00:00:00Z",
      "updated_at": "2024-01-01T00:00:00Z"
    }
  ]
}
```

## Frontend Setup (React Native)

### 1. Firebase Configuration Files

**Android:** `android/app/google-services.json`
- Already present in the project
- Downloaded from Firebase Console → Project Settings → Android app

**iOS:** `ios/gymfuel/GoogleService-Info.plist`
- Download from Firebase Console → Project Settings → iOS app
- Add to Xcode project

### 2. Dependencies

```json
{
  "@react-native-firebase/app": "^18.x.x",
  "@react-native-firebase/messaging": "^18.x.x"
}
```

Already installed in the project.

### 3. Frontend Implementation

The FCM implementation is in `src/services/pushNotifications.ts`:

**Key Functions:**
- `checkFcmHealth()` - Checks permissions, gets token, registers with backend
- `usePushNotifications()` - React hook for setting up FCM listeners
- `requestNotificationPermission()` - Handles Android 13+ permissions

**Usage in App:**
```typescript
import { usePushNotifications } from './services/pushNotifications';

function App() {
  const isAuthenticated = useAppSelector(state => state.auth.token);
  usePushNotifications(Boolean(isAuthenticated));
  
  return <YourApp />;
}
```

## Token Generation Flow

### Important: Tokens are Generated CLIENT-SIDE

**Common Misconception:** Backend generates FCM tokens ❌

**Correct Flow:** ✅
1. Mobile app initializes Firebase SDK
2. Firebase SDK communicates with Firebase servers
3. Firebase servers generate a unique token for the device
4. Token is returned to the mobile app
5. Mobile app sends token to backend for storage
6. Backend uses token to send notifications via Firebase Admin SDK

**Why Client-Side?**
- Tokens are device-specific and tied to the Firebase project
- Firebase SDK handles token generation, refresh, and validation
- Backend only needs to store and use tokens, not generate them

## Sending Notifications

### From Backend Code

```python
from apps.notifications.services import PushNotificationService

# Send to a specific user
PushNotificationService.send_to_user(
    user=user_instance,
    title='💧 Time to Hydrate!',
    body='You haven\'t logged water in a while.',
    data={'type': 'water_reminder', 'custom_key': 'custom_value'}
)

# Send to multiple tokens (batch)
tokens = ['token1', 'token2', 'token3']
PushNotificationService.send_multicast(
    tokens=tokens,
    title='Notification Title',
    body='Notification Body',
    data={'key': 'value'}
)
```

### Automated Notifications (Celery)

Water reminders are sent automatically via Celery tasks:

```python
# apps/water/tasks.py
@shared_task
def send_water_reminder(user_id: int):
    user = User.objects.get(id=user_id)
    PushNotificationService.send_to_user(
        user=user,
        title='💧 Time to Hydrate!',
        body='Stay on track with your daily goal!',
        data={'type': 'water_reminder'}
    )
```

## Testing FCM

### 1. Backend Health Check
```bash
curl -X GET http://localhost:8000/api/v1/notifications/health/ \
  -H "Authorization: Bearer YOUR_JWT_TOKEN"
```

### 2. Send Test Notification
```bash
curl -X POST http://localhost:8000/api/v1/notifications/test/ \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"title": "Test", "body": "Hello from backend!"}'
```

### 3. Frontend Test
In the mobile app, the FCM health check runs automatically on login and shows a toast with the result.

## Troubleshooting

### Backend Issues

**Problem:** `Firebase init failed: [Errno 2] No such file or directory`
**Solution:** Ensure `firebase_credentials.json` exists in the backend root directory

**Problem:** `Firebase init failed: Invalid service account credentials`
**Solution:** Re-download the service account key from Firebase Console

**Problem:** `No active tokens for user`
**Solution:** User needs to log in to the mobile app to register their device token

### Frontend Issues

**Problem:** `No device token received`
**Solution:** 
- Check if `google-services.json` (Android) or `GoogleService-Info.plist` (iOS) is present
- Verify Firebase project configuration
- Check if app has notification permissions

**Problem:** `Backend device registration failed`
**Solution:**
- Verify user is authenticated (has valid JWT token)
- Check backend API is running and accessible
- Check network connectivity

**Problem:** Notifications not appearing
**Solution:**
- Verify token is registered: `GET /api/v1/notifications/tokens/`
- Send test notification: `POST /api/v1/notifications/test/`
- Check device notification settings
- For Android: Check battery optimization settings

## Token Lifecycle

### Token Refresh
FCM tokens can be refreshed by Firebase. The app handles this automatically:

```typescript
messaging().onTokenRefresh(async token => {
  await notificationsApi.registerDevice({
    token,
    platform: Platform.OS,
  });
});
```

### Token Deactivation
Tokens are automatically deactivated when:
- Firebase returns `UnregisteredError` (token no longer valid)
- User explicitly deregisters the device
- User logs out (optional - currently not implemented)

## Security Considerations

1. **JWT Authentication:** All notification endpoints require authentication
2. **User Isolation:** Users can only register/deregister their own tokens
3. **Token Privacy:** Tokens are stored securely and not exposed in logs
4. **Credentials Security:** Keep `firebase_credentials.json` out of version control (in `.gitignore`)

## Production Checklist

- [ ] Firebase credentials file is present and valid
- [ ] `FIREBASE_CREDENTIALS_PATH` is set in production `.env`
- [ ] Firebase Admin SDK is installed (`firebase-admin==6.5.0`)
- [ ] Mobile apps have correct `google-services.json` / `GoogleService-Info.plist`
- [ ] Notification permissions are requested on app startup
- [ ] Token registration happens after successful login
- [ ] Celery is running for automated notifications
- [ ] Health check endpoint returns `healthy: true`
- [ ] Test notifications are working

## Additional Resources

- [Firebase Cloud Messaging Documentation](https://firebase.google.com/docs/cloud-messaging)
- [Firebase Admin SDK Python](https://firebase.google.com/docs/admin/setup)
- [React Native Firebase](https://rnfirebase.io/)
- [FCM HTTP v1 API](https://firebase.google.com/docs/reference/fcm/rest/v1/projects.messages)

## Support

For issues or questions:
1. Check the health endpoint: `/api/v1/notifications/health/`
2. Review backend logs for Firebase initialization errors
3. Test with the test notification endpoint
4. Verify mobile app has valid Firebase configuration files
