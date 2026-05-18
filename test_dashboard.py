import requests
import json
import random

BASE_URL = 'http://127.0.0.1:8000/api/v1'

def test_dashboard():
    print("==================================================")
    print("      GYMFUEL DASHBOARD API TEST                  ")
    print("==================================================\n")

    # 1. SETUP USER & PROFILE
    email = f"dashboard_tester_{random.randint(1000, 9999)}@gymfuel.com"
    password = "StrongPassword123!"
    
    print(f"[*] Creating test user: {email}...")
    requests.post(f"{BASE_URL}/auth/register/", json={
        "email": email, "password": password, "password2": password, "full_name": "Dashboard Tester"
    })
    
    login_res = requests.post(f"{BASE_URL}/auth/login/", json={"email": email, "password": password})
    if not str(login_res.status_code).startswith('2'):
        print("[FAIL] Could not login. Is server running?")
        return
        
    token = login_res.json().get('access')
    headers = {"Authorization": f"Bearer {token}"}

    # 2. CREATE PROFILE
    print("[*] Creating profile...")
    prof_res = requests.post(f"{BASE_URL}/profile/create/", headers=headers, json={
        "age": 25,
        "gender": "female",
        "city": "Lahore",
        "weight_kg": 65.0,
        "height_cm": 160.0,
        "activity_level": "moderately_active",
        "dietary_preference": "non_veg",
        "fitness_phase": "maintenance",
        "budget_pkr": 20000,
        "medical_conditions": [],
        "allergens": []
    })
    print(prof_res.text)

    # 3. LOG WATER
    print("[*] Logging water...")
    requests.post(f"{BASE_URL}/water/", headers=headers, json={"amount_ml": 500})
    requests.post(f"{BASE_URL}/water/", headers=headers, json={"amount_ml": 250})

    # 4. LOG STEPS
    print("[*] Logging steps...")
    requests.post(f"{BASE_URL}/steps/", headers=headers, json={"step_count": 5500, "source": "manual"})

    # 5. LOG MEAL
    print("[*] Logging meal...")
    requests.post(f"{BASE_URL}/meals/", headers=headers, json={
        "meal_name": "Chicken Tikka",
        "protein_g": 30.5,
        "carbs_g": 10.0,
        "fats_g": 15.0,
        "calories": 400.0,
        "cost_pkr": 600.0,
        "is_ai_suggested": False
    })

    # 6. FETCH DASHBOARD
    print("\n[*] Fetching Progress Dashboard...")
    res = requests.get(f"{BASE_URL}/profile/dashboard/", headers=headers)
    
    if res.status_code == 200:
        print("[OK] Dashboard API Success!")
        print(json.dumps(res.json(), indent=2))
    else:
        print(f"[FAIL] Failed ({res.status_code}): {res.text}")

if __name__ == '__main__':
    try:
        test_dashboard()
    except requests.exceptions.ConnectionError:
        print("❌ Cannot connect to 127.0.0.1:8000")
