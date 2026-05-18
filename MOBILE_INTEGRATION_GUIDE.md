# GymFuel AI: Mobile Integration Guide (Backend -> Frontend)

This guide explains how to connect your **React Native (or Flutter/Native)** mobile application to this Django backend running on your local machine.

## 1. Network Configuration (The Most Important Step)
When developing a mobile app, **`localhost` inside the app refers to the phone/emulator itself**, not your computer. You must point the app to your computer's IP address.

### A. Find your Local IP Address
1. Open a terminal on your computer.
2. Run `ipconfig` (Windows) or `ifconfig` (Mac/Linux).
3. Look for the `IPv4 Address` (e.g., `192.168.10.5`).

### B. Update Django to Allow Connections
Ensure your `.env` or `settings/base.py` allows your IP. Currently, we have:
```python
ALLOWED_HOSTS = ['*'] # This is set for development ease
CORS_ALLOWED_ORIGINS = [
    'http://localhost:8081', # React Native Metro Bundler
    'http://192.168.xx.xx:8081', # Replace with your IP
]
```

---

## 2. API Base URL
In your React Native project, create an `apiConfig.js` file:

```javascript
// Replace with YOUR IPv4 address found in Step 1
const IP_ADDRESS = "192.168.10.5"; 

export const API_BASE_URL = `http://${IP_ADDRESS}:8000/api/v1`;
export const WS_BASE_URL = `ws://${IP_ADDRESS}:8000/ws`;
```

---

## 3. Authentication Flow (JWT)
The backend uses **JWT (JSON Web Tokens)**.

1.  **Login**: `POST /auth/login/` with `{ "email": "...", "password": "..." }`.
2.  **Store**: Save the `access` and `refresh` tokens using `AsyncStorage` (React Native) or `SecureStore`.
3.  **Use**: Add the access token to the `Authorization` header for every subsequent request.

### Example: Fetching the Profile
```javascript
import AsyncStorage from '@react-native-async-storage/async-storage';

const getProfile = async () => {
  const token = await AsyncStorage.getItem('userToken');
  
  const response = await fetch(`${API_BASE_URL}/profile/`, {
    method: 'GET',
    headers: {
      'Authorization': `Bearer ${token}`,
      'Content-Type': 'application/json',
    },
  });
  
  return await response.json();
};
```

---

## 4. Integrating the AI Chat (Streaming)
We have implemented **WebSockets** for a premium real-time experience.

```javascript
const connectChat = () => {
  const ws = new WebSocket(`${WS_BASE_URL}/ai_engine/chat/`);

  ws.onopen = () => {
    // Send your message
    ws.send(json.stringify({ "message": "What should I eat for lunch?" }));
  };

  ws.onmessage = (e) => {
    const data = JSON.parse(e.data);
    if (data.type === 'token') {
      // Append this token to your UI chat bubble for a "typing" effect
      console.log("Token:", data.token);
    }
  };
};
```

---

## 5. Key Endpoints for Mobile Screens

| Screen | Method | Endpoint | Description |
| :--- | :--- | :--- | :--- |
| **Home/Dashboard** | `GET` | `/profile/dashboard/` | Get steps, water, and budget in ONE call. |
| **Onboarding** | `POST` | `/profile/create/` | Submit the 7-step health form. |
| **AI Chat** | `POST` | `/ai/chat/` | Standard REST chat (if not using WebSockets). |
| **Water Tracker** | `POST` | `/water/` | Log an amount of water in ml. |
| **Step Tracker** | `POST` | `/steps/` | Sync steps from HealthKit/Google Fit. |

---

## 6. Troubleshooting Connections

### "Connection Refused" (Emulator)
- **Android Emulator**: Use `http://10.0.2.2:8000` instead of `localhost`.
- **iOS Simulator**: `localhost:8000` usually works, but using your **IP address** is safer for both.

### "CORS Error"
- Make sure the URL you see in your Metro Bundler (e.g., `http://localhost:8081`) is added to `CORS_ALLOWED_ORIGINS` in `gymfuel/settings/base.py`.

### "Network Request Failed" (Physical Device)
- Ensure both your computer and your phone are on the **SAME Wi-Fi network**.
- Check your computer's firewall; it might be blocking port `8000`.

---
**Prepared by GymFuel AI Backend Team**
