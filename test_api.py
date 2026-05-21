"""
GymFuel Backend - Full API Endpoint Test Script
Tests every single URL endpoint in the project.
Make sure 'python manage.py runserver' is running before executing this.
"""
import requests
import random
from datetime import date

BASE_URL = 'https://backend-gymfuel-2.onrender.com/api/v1'
PASS_COUNT = 0
FAIL_COUNT = 0


def print_result(name, res):
    global PASS_COUNT, FAIL_COUNT
    # Truncate long HTML error responses
    body = res.text
    if len(body) > 300:
        body = body[:300] + '...(truncated)'
    if str(res.status_code).startswith('2'):
        PASS_COUNT += 1
        print(f"  [OK]   {name} ({res.status_code})")
    else:
        FAIL_COUNT += 1
        print(f"  [FAIL] {name} ({res.status_code})")
        print(f"         {body}")


def test_all_endpoints():
    print("=" * 60)
    print("  GYMFUEL BACKEND - FULL API TEST")
    print("=" * 60)

    # ------------------------------------------------------------ #
    # 1. AUTH ENDPOINTS
    # ------------------------------------------------------------ #
    print("\n--- 1. AUTHENTICATION ---")

    email = f"testuser_{random.randint(10000, 99999)}@gymfuel.com"
    password = "StrongPassword123!"

    # 1a. Register
    res = requests.post(f"{BASE_URL}/auth/register/", json={
        "email": email,
        "password": password,
        "password2": password,
        "full_name": "Test User"
    })
    print_result("POST /auth/register/", res)

    # 1b. Login
    res = requests.post(f"{BASE_URL}/auth/login/", json={
        "email": email,
        "password": password
    })
    print_result("POST /auth/login/", res)

    if not str(res.status_code).startswith('2'):
        print("\n  >> Cannot continue without a token. Exiting.")
        return

    data = res.json()
    access_token = data.get('access')
    refresh_token = data.get('refresh')
    headers = {"Authorization": f"Bearer {access_token}"}

    # 1c. Get Current User (me)
    res = requests.get(f"{BASE_URL}/auth/me/", headers=headers)
    print_result("GET  /auth/me/", res)

    # 1d. Refresh Token
    res = requests.post(f"{BASE_URL}/auth/refresh/", json={
        "refresh": refresh_token
    })
    print_result("POST /auth/refresh/", res)
    if res.status_code == 200:
        data = res.json()
        access_token = data.get('access')
        refresh_token = data.get('refresh')
        headers = {"Authorization": f"Bearer {access_token}"}

    # ------------------------------------------------------------ #
    # 2. PROFILE ENDPOINTS
    # ------------------------------------------------------------ #
    print("\n--- 2. USER PROFILE ---")

    # 2a. Create Profile
    res = requests.post(f"{BASE_URL}/profile/create/", headers=headers, json={
        "age": 25,
        "gender": "male",
        "city": "Lahore",
        "weight_kg": 75.0,
        "height_cm": 180.5,
        "body_fat_percent": 18.0,
        "activity_level": "moderately_active",
        "dietary_preference": "no_pref",
        "fitness_phase": "maintenance",
        "budget_pkr": 30000,
        "medical_conditions": [],
        "allergens": []
    })
    print_result("POST /profile/create/", res)

    # 2b. Get Profile
    res = requests.get(f"{BASE_URL}/profile/", headers=headers)
    print_result("GET  /profile/", res)

    # 2c. Update Phase
    res = requests.post(f"{BASE_URL}/profile/phase/", headers=headers, json={
        "phase": "cutting"
    })
    print_result("POST /profile/phase/", res)

    # 2d. Get Phase History
    res = requests.get(f"{BASE_URL}/profile/phase/history/", headers=headers)
    print_result("GET  /profile/phase/history/", res)

    # ------------------------------------------------------------ #
    # 3. MEAL ENDPOINTS
    # ------------------------------------------------------------ #
    print("\n--- 3. MEALS ---")

    # 3a. Create Meal Log
    res = requests.post(f"{BASE_URL}/meals/", headers=headers, json={
        "meal_name": "Grilled Chicken with Rice",
        "protein_g": 45.5,
        "carbs_g": 40.0,
        "fats_g": 10.5,
        "calories": 450,
        "cost_pkr": 350
    })
    print_result("POST /meals/", res)
    meal_id = res.json().get('id') if str(res.status_code).startswith('2') else None

    # 3b. List Meals
    res = requests.get(f"{BASE_URL}/meals/", headers=headers)
    print_result("GET  /meals/", res)

    # 3c. Get Specific Meal
    if meal_id:
        res = requests.get(f"{BASE_URL}/meals/{meal_id}/", headers=headers)
        print_result(f"GET  /meals/{meal_id}/", res)

    # 3d. Daily Summary
    res = requests.get(f"{BASE_URL}/meals/summary/", headers=headers)
    print_result("GET  /meals/summary/", res)

    # 3e. Save AI Meal
    res = requests.post(f"{BASE_URL}/meals/save-ai/", headers=headers, json={
        "ai_data": {
            "meal_name": "AI Protein Bowl",
            "macros": {
                "protein_g": 50,
                "carbs_g": 30,
                "fats_g": 12,
                "calories": 420
            },
            "total_cost_pkr": 400,
            "ingredients": [],
            "instructions": ["Mix everything together"],
            "preparation_time_minutes": 15
        }
    })
    print_result("POST /meals/save-ai/", res)

    # 3f. Delete Meal
    if meal_id:
        res = requests.delete(f"{BASE_URL}/meals/{meal_id}/", headers=headers)
        print_result(f"DEL  /meals/{meal_id}/", res)

    # ------------------------------------------------------------ #
    # 4. WATER ENDPOINTS
    # ------------------------------------------------------------ #
    print("\n--- 4. WATER TRACKING ---")

    # 4a. Log Water
    res = requests.post(f"{BASE_URL}/water/", headers=headers, json={
        "amount_ml": 500
    })
    print_result("POST /water/", res)
    water_id = res.json().get('id') if str(res.status_code).startswith('2') else None

    # 4b. List Water Logs
    res = requests.get(f"{BASE_URL}/water/", headers=headers)
    print_result("GET  /water/", res)

    # 4c. Water Daily Summary
    res = requests.get(f"{BASE_URL}/water/summary/", headers=headers)
    print_result("GET  /water/summary/", res)

    # 4d. Get Reminder Settings
    res = requests.get(f"{BASE_URL}/water/reminder-settings/", headers=headers)
    print_result("GET  /water/reminder-settings/", res)

    # 4e. Update Reminder Settings
    res = requests.put(f"{BASE_URL}/water/reminder-settings/", headers=headers, json={
        "water_reminder_interval_hours": 2,
        "meal_reminder_times": ["08:00", "13:00", "19:00"],
        "notifications_enabled": True
    })
    print_result("PUT  /water/reminder-settings/", res)

    # 4f. Delete Water Log
    if water_id:
        res = requests.delete(f"{BASE_URL}/water/{water_id}/", headers=headers)
        print_result(f"DEL  /water/{water_id}/", res)

    # ------------------------------------------------------------ #
    # 5. STEPS ENDPOINTS
    # ------------------------------------------------------------ #
    print("\n--- 5. STEP TRACKING ---")

    # 5a. Log Steps
    today = date.today().isoformat()
    res = requests.post(f"{BASE_URL}/steps/", headers=headers, json={
        "step_count": 6500,
        "date": today,
        "source": "manual"
    })
    print_result("POST /steps/", res)

    # 5b. List Steps
    res = requests.get(f"{BASE_URL}/steps/", headers=headers)
    print_result("GET  /steps/", res)

    # 5c. Today's Steps
    res = requests.get(f"{BASE_URL}/steps/today/", headers=headers)
    print_result("GET  /steps/today/", res)

    # ------------------------------------------------------------ #
    # 6. AI CHAT ENDPOINTS
    # ------------------------------------------------------------ #
    print("\n--- 6. AI CHAT ENGINE ---")

    # 6a. Chat (this may fail due to HuggingFace/OpenAI lib mismatch - known issue)
    print("  (Sending message to AI, please wait...)")
    res = requests.post(f"{BASE_URL}/ai/chat/", headers=headers, json={
        "message": "Suggest me a high-protein lunch under PKR 400"
    })
    print_result("POST /ai/chat/", res)

    # 6b. List Chat Sessions
    res = requests.get(f"{BASE_URL}/ai/sessions/", headers=headers)
    print_result("GET  /ai/sessions/", res)
    sessions = res.json() if str(res.status_code).startswith('2') else {}
    session_list = sessions.get('results', sessions) if isinstance(sessions, dict) else sessions

    # 6c. Get Specific Session
    if isinstance(session_list, list) and len(session_list) > 0:
        sid = session_list[0].get('id')
        if sid:
            res = requests.get(f"{BASE_URL}/ai/sessions/{sid}/", headers=headers)
            print_result(f"GET  /ai/sessions/{sid}/", res)

    # 6d. Clear Memory
    res = requests.post(f"{BASE_URL}/ai/memory/clear/", headers=headers)
    print_result("POST /ai/memory/clear/", res)

    # ------------------------------------------------------------ #
    # 7. NOTIFICATIONS ENDPOINTS
    # ------------------------------------------------------------ #
    print("\n--- 7. PUSH NOTIFICATIONS ---")

    # 7a. Register Device
    fake_token = f"fcm_test_token_{random.randint(10000, 99999)}"
    res = requests.post(f"{BASE_URL}/notifications/device/register/", headers=headers, json={
        "token": fake_token,
        "platform": "android"
    })
    print_result("POST /notifications/device/register/", res)

    # 7b. Deregister Device
    res = requests.delete(f"{BASE_URL}/notifications/device/deregister/", headers=headers, json={
        "token": fake_token
    })
    print_result("DEL  /notifications/device/deregister/", res)

    # ------------------------------------------------------------ #
    # 8. LOGOUT (last, since it blacklists the refresh token)
    # ------------------------------------------------------------ #
    print("\n--- 8. LOGOUT ---")

    res = requests.post(f"{BASE_URL}/auth/logout/", headers=headers, json={
        "refresh": refresh_token
    })
    print_result("POST /auth/logout/", res)

    # ------------------------------------------------------------ #
    # SUMMARY
    # ------------------------------------------------------------ #
    print("\n" + "=" * 60)
    print(f"  RESULTS:  {PASS_COUNT} passed  |  {FAIL_COUNT} failed")
    print("=" * 60)


if __name__ == '__main__':
    try:
        test_all_endpoints()
    except requests.exceptions.ConnectionError:
        print("[FAIL] Cannot connect! Make sure 'python manage.py runserver' is running.")
