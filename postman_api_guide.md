# GymFuel API Testing Guide for Postman

This guide provides step-by-step instructions and dummy JSON data to help you test all the GymFuel API endpoints using Postman.

## ⚙️ Initial Setup

1. Open Postman.
2. Set your base URL in your mind to: `http://127.0.0.1:8000`
3. All data will be sent in JSON format. Ensure you do the following for every `POST` and `PUT` request:
   - Go to the **Body** tab.
   - Select **raw**.
   - Change the dropdown from "Text" to **JSON**.

---

## 1️⃣ Authentication

### Register a New User
- **Method:** `POST`
- **URL:** `http://127.0.0.1:8000/api/v1/auth/register/`
- **Body (JSON):**
```json
{
    "email": "testuser@gymfuel.com",
    "password": "StrongPassword123!",
    "password2": "StrongPassword123!",
    "full_name": "Test User"
}
```

### Login (Get Tokens)
- **Method:** `POST`
- **URL:** `http://127.0.0.1:8000/api/v1/auth/login/`
- **Body (JSON):**
```json
{
    "email": "testuser@gymfuel.com",
    "password": "StrongPassword123!"
}
```
> ⚠️ **CRITICAL STEP:** When you log in, the server will respond with an `access` token and a `refresh` token. Copy the long text inside the `access` token. You will need this for ALL following requests.

---

## 🔐 How to use the Access Token in Postman
For every endpoint below this point, you must prove you are logged in.
1. In Postman, go to the **Authorization** tab.
2. In the **Type** dropdown, select **Bearer Token**.
3. Paste your `access` token into the **Token** field.

---

## 2️⃣ Profile Management

### Create User Profile
- **Method:** `POST`
- **URL:** `http://127.0.0.1:8000/api/v1/profile/create/`
- **Body (JSON):**
```json
{
    "date_of_birth": "1995-05-15",
    "gender": "M",
    "height_cm": 180.5,
    "weight_kg": 75.0,
    "activity_level": "MODERATE",
    "dietary_preference": "OMNIVORE",
    "current_phase": "MAINTENANCE"
}
```

### Update Current Fitness Phase
- **Method:** `POST`
- **URL:** `http://127.0.0.1:8000/api/v1/profile/phase/`
- **Body (JSON):**
```json
{
    "phase": "CUTTING"
}
```

---

## 3️⃣ Meals and Nutrition

### Log a Meal manually
- **Method:** `POST`
- **URL:** `http://127.0.0.1:8000/api/v1/meals/`
- **Body (JSON):**
```json
{
    "meal_type": "LUNCH",
    "food_items": "Grilled Chicken breast, 1 cup brown rice, broccoli",
    "calories": 450,
    "protein_g": 45.5,
    "carbs_g": 40.0,
    "fats_g": 10.5
}
```

### Get Today's Meal Summary
- **Method:** `GET`
- **URL:** `http://127.0.0.1:8000/api/v1/meals/summary/`
- *(No body required, just the Bearer Token)*

---

## 4️⃣ Water Tracking

### Log Water Intake
- **Method:** `POST`
- **URL:** `http://127.0.0.1:8000/api/v1/water/`
- **Body (JSON):**
```json
{
    "amount_ml": 500
}
```

### Set Water Reminder Preferences
- **Method:** `PUT`
- **URL:** `http://127.0.0.1:8000/api/v1/water/reminder-settings/`
- **Body (JSON):**
```json
{
    "reminders_enabled": true,
    "interval_minutes": 60,
    "start_time": "08:00:00",
    "end_time": "22:00:00"
}
```

---

## 5️⃣ Step Tracking

### Log Steps
- **Method:** `POST`
- **URL:** `http://127.0.0.1:8000/api/v1/steps/`
- **Body (JSON):**
```json
{
    "count": 5500
}
```

### Get Today's Steps
- **Method:** `GET`
- **URL:** `http://127.0.0.1:8000/api/v1/steps/today/`
- *(No body required)*

---

## 6️⃣ AI Chat Engine

### Send a Message to the AI
- **Method:** `POST`
- **URL:** `http://127.0.0.1:8000/api/v1/ai/chat/`
- **Body (JSON):**
```json
{
    "message": "I want to start a cutting phase. What should my daily calorie goal be?"
}
```

### View Chat History
- **Method:** `GET`
- **URL:** `http://127.0.0.1:8000/api/v1/ai/sessions/`
- *(No body required)*

---

## 7️⃣ Push Notifications

### Register a Device Token (Usually done automatically by the mobile app)
- **Method:** `POST`
- **URL:** `http://127.0.0.1:8000/api/v1/notifications/device/register/`
- **Body (JSON):**
```json
{
    "token": "eYabc123...very_long_firebase_token...xyz",
    "device_type": "android"
}
```
