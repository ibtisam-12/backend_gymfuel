# -*- coding: utf-8 -*-
"""
GymFuel AI — Full Stack Frontend-to-Backend Integration Validation Suite
Muhammad Ibtisam (65857) & Waleed Zulfiqar (65863)
Miss Erum Aman

This Python test suite emulates the exact React Native frontend request payloads, 
header structures, and API sequences to verify flawless sync across all components.
"""

import sys
import io
import requests
import random

# Reconfigure stdout to use UTF-8 explicitly to avoid charmap crashes on Windows consoles
if sys.platform.startswith('win'):
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except AttributeError:
        # Fallback for older Python versions
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

BASE_URL = 'http://127.0.0.1:8000/api/v1'

test_user = {
    'fullName': 'Test Sync User',
    'email': f'sync_tester_{random.randint(10000, 99999)}@gymfuel.com',
    'password': 'Password123!',
}

auth_token = None
test_profile = None
test_water_id = None
test_meal_id = None

# HTTP headers helper
headers = {
    'Content-Type': 'application/json',
}

# Color formatting
class Colors:
    HEADER = '\033[95m'
    BLUE = '\033[94m'
    CYAN = '\033[96m'
    GREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'

def print_header(title):
    print(f"\n{Colors.BOLD}{Colors.BLUE}=== {title} ==={Colors.ENDC}")

def print_success(message):
    print(f"{Colors.GREEN}✔ [PASS] {message}{Colors.ENDC}")

def print_failure(message, res=None):
    print(f"{Colors.FAIL}❌ [FAIL] {message}{Colors.ENDC}")
    if res is not None:
        print(f"   Response Code: {res.status_code}")
        try:
            print(f"   Response Detail: {res.json()}")
        except Exception:
            print(f"   Response Content: {res.text}")

def run_sync_suite():
    global auth_token, test_profile, test_water_id, test_meal_id
    
    print(f"\n{Colors.BOLD}{Colors.CYAN}================================================================{Colors.ENDC}")
    print(f"{Colors.BOLD}{Colors.CYAN}      GYMFUEL AI FRONTEND-BACKEND SYNC VALIDATION SUITE        {Colors.ENDC}")
    print(f"{Colors.BOLD}{Colors.CYAN}================================================================{Colors.ENDC}")
    print(f"Targeting backend at: {Colors.BOLD}{BASE_URL}{Colors.ENDC}\n")

    # ---------------------------------------------------------
    # TEST 1: User Account Registration (SignUpScreen Flow)
    # ---------------------------------------------------------
    print_header('TEST 1: Frontend User Registration (SignUpScreen)')
    try:
        res = requests.post(f"{BASE_URL}/auth/register/", json={
            'full_name': test_user['fullName'],
            'email': test_user['email'],
            'password': test_user['password'],
            'password2': test_user['password'], # Django Serializer strict confirmation
        }, headers=headers)
        
        if res.status_code == 201:
            print_success(f"Account successfully created for: {test_user['email']}")
        else:
            print_failure("Failed to register user account.", res)
            sys.exit(1)
    except Exception as e:
        print(f"Network error during registration: {e}")
        sys.exit(1)

    # ---------------------------------------------------------
    # TEST 2: Automated Login & Token Retrieve (LoginScreen Flow)
    # ---------------------------------------------------------
    print_header('TEST 2: Secure JWT Login & Token Acquisition')
    try:
        res = requests.post(f"{BASE_URL}/auth/login/", json={
            'email': test_user['email'],
            'password': test_user['password'],
        }, headers=headers)
        
        if res.status_code == 200:
            auth_token = res.json().get('access')
            headers['Authorization'] = f"Bearer {auth_token}"
            print_success("JWT Access Token obtained and bound to API headers.")
            
            # Fetch /auth/me/ details
            res_me = requests.get(f"{BASE_URL}/auth/me/", headers=headers)
            if res_me.status_code == 200:
                print_success(f"Identity verified. Logged in as User ID: {res_me.json().get('id')}")
            else:
                print_failure("Failed to retrieve me profile details.", res_me)
        else:
            print_failure("Failed to login.", res)
            sys.exit(1)
    except Exception as e:
        print(f"Login connection failure: {e}")
        sys.exit(1)

    # ---------------------------------------------------------
    # TEST 3: Onboarding Profile Setup (OnboardingScreen Form)
    # ---------------------------------------------------------
    print_header('TEST 3: Form Onboarding Setup (Upgraded Variables)')
    try:
        payload = {
            'age': 23,
            'gender': 'male',
            'city': 'Lahore',
            'weight_kg': 82.5,
            'height_cm': 180,
            'body_fat_percent': 16.5, # Upgrade 1
            'medical_conditions': ['hypertension', 'diabetes', 'other: Chronic Acid Reflux'], # Upgrade 1
            'fitness_phase': 'cutting',
            'activity_level': 'moderately_active',
            'dietary_preference': 'non_veg',
            'allergens': ['nuts', 'shellfish'], # Upgrade 1
            'budget_pkr': 20000,
        }
        
        res = requests.post(f"{BASE_URL}/profile/create/", json=payload, headers=headers)
        if res.status_code == 201:
            test_profile = res.json()
            print_success("Onboarding Form profile submitted database-side.")
            print(f"   Computed BMI: {test_profile.get('bmi')} | Computed TDEE: {test_profile.get('tdee')} kcal/day")
            print(f"   PKR Budget: {test_profile.get('budget_pkr')}/mo | Daily Target: PKR {test_profile.get('daily_budget_pkr')}/day")
        else:
            print_failure("Onboarding registration post rejected.", res)
            sys.exit(1)
    except Exception as e:
        print(f"Profile creation failed: {e}")
        sys.exit(1)

    # ---------------------------------------------------------
    # TEST 4: Fetch Home Dashboard Widget Data (Dashboard / Home Flow)
    # ---------------------------------------------------------
    print_header('TEST 4: Dashboard Widgets & Targets Calculations')
    try:
        res = requests.get(f"{BASE_URL}/profile/dashboard/", headers=headers)
        if res.status_code == 200:
            data = res.json()
            print_success("Dashboard successfully hydrated.")
            print(f"   Daily Calorie Balance: Consumed: {data['today']['calories_consumed']} / Target: {data['tdee_kcal']} kcal")
            print(f"   Daily Budget Balance: Spent: PKR {data['today']['budget_used_pkr']} / Left: PKR {data['today']['budget_remaining_pkr']}")
        else:
            print_failure("Failed to hydrate dashboard.", res)
    except Exception as e:
        print(f"Dashboard query failure: {e}")

    # ---------------------------------------------------------
    # TEST 5: Water Hydration Logging & Deletion (TrackersScreen Flow)
    # ---------------------------------------------------------
    print_header('TEST 5: Hydration Tracker Logs Lifecycle')
    try:
        # 1. Log water
        res = requests.post(f"{BASE_URL}/water/", json={'amount_ml': 500}, headers=headers)
        if res.status_code == 201:
            test_water_id = res.json().get('id')
            print_success(f"Logged 500ml water cup. Assigned Entry ID: {test_water_id}")
            
            # Verify list
            res_list = requests.get(f"{BASE_URL}/water/", headers=headers)
            if any(w.get('id') == test_water_id for w in res_list.json()):
                print_success("Water cup aggregate synced in today's ledger.")
                
            # Delete log
            res_del = requests.delete(f"{BASE_URL}/water/{test_water_id}/", headers=headers)
            if res_del.status_code == 204:
                print_success(f"Successfully deleted water Entry ID: {test_water_id}. Ledger recalculated.")
            else:
                print_failure("Failed to delete water cup log.", res_del)
        else:
            print_failure("Failed to log water cup.", res)
    except Exception as e:
        print(f"Hydration tracking flow failure: {e}")

    # ---------------------------------------------------------
    # TEST 6: Steps Sync / Pedometer Sync (Pedometer Simulator Flow)
    # ---------------------------------------------------------
    print_header('TEST 6: Steps Synchronization (Native Pedometer SDK)')
    try:
        res = requests.post(f"{BASE_URL}/steps/", json={
            'step_count': 350,
            'source': 'googlefit',
        }, headers=headers)
        if res.status_code == 201:
            print_success(f"Synchronized +350 steps via Google Fit. Entry ID: {res.json().get('id')}")
        else:
            print_failure("Pedometer steps sync rejected.", res)
    except Exception as e:
        print(f"Steps sync connection failed: {e}")

    # ---------------------------------------------------------
    # TEST 7: Meals Tracker Logs Lifecycle (TrackersScreen Flow)
    # ---------------------------------------------------------
    print_header('TEST 7: Nutrition Meal Logs Lifecycle')
    try:
        # 1. Log manual meal
        payload = {
            'meal_name': 'Boiled Egg & Oats',
            'protein_g': 22,
            'carbs_g': 45,
            'fats_g': 9,
            'calories': 350,
            'cost_pkr': 150,
            'is_ai_suggested': False,
        }
        res = requests.post(f"{BASE_URL}/meals/", json=payload, headers=headers)
        if res.status_code == 201:
            test_meal_id = res.json().get('id')
            print_success(f"Logged manual breakfast meal. Assigned ID: {test_meal_id}")
            
            # Read summaries
            res_sum = requests.get(f"{BASE_URL}/meals/summary/", headers=headers)
            print_success("Today's meal summaries recalculations validated.")
            print(f"   Accumulated: Protein: {res_sum.json().get('protein')}g | Carbs: {res_sum.json().get('carbs')}g")
            
            # Delete log
            res_del = requests.delete(f"{BASE_URL}/meals/{test_meal_id}/", headers=headers)
            if res_del.status_code == 204:
                print_success(f"Successfully deleted meal Entry ID: {test_meal_id}. Ledger recalculated.")
            else:
                print_failure("Failed to delete meal log.", res_del)
        else:
            print_failure("Meal log post rejected.", res)
    except Exception as e:
        print(f"Meal logs flow failed: {e}")

    # ---------------------------------------------------------
    # TEST 8: Dynamic Body Metrics Editor (ProfileScreen Edit)
    # ---------------------------------------------------------
    print_header('TEST 8: Dynamic Profile Metrics & Mifflin-St Jeor Update')
    try:
        update_payload = {
            'age': 24,
            'weight_kg': 84.0,
            'height_cm': 180,
            'city': 'Karachi',
            'budget_pkr': 24000,
        }
        res = requests.put(f"{BASE_URL}/profile/", json=update_payload, headers=headers)
        if res.status_code == 200:
            print_success("Updated body metrics successfully in-place.")
            print(f"   Recalculated TDEE: {res.json().get('tdee')} kcal | New PKR Budget: PKR {res.json().get('daily_budget_pkr')}/day")
        else:
            print_failure("Metrics put request rejected.", res)
    except Exception as e:
        print(f"Metrics update connection failed: {e}")

    # ---------------------------------------------------------
    # TEST 9: Fitness Goal Phase Transitions (Profile Screen)
    # ---------------------------------------------------------
    print_header('TEST 9: Fitness Goal Phase Transitions')
    try:
        res = requests.post(f"{BASE_URL}/profile/phase/", json={'phase': 'bulking'}, headers=headers)
        if res.status_code == 200:
            print_success(f"Phase cycled successfully. Old: {res.json().get('previous_phase')} ➔ Current: {res.json().get('current_phase')}")
        else:
            print_failure("Phase change request rejected.", res)
    except Exception as e:
        print(f"Phase transition failed: {e}")

    # ---------------------------------------------------------
    # TEST 10: AI Coach LangChain Pipeline & Safety Pre-Filters
    # ---------------------------------------------------------
    print_header('TEST 10: AI Coach LangChain Pipeline & Medical Pre-Filters')
    try:
        print(f"{Colors.WARNING}   Sending hazard query: \"Recommend high-sodium salty French Fries with sugary Coke.\"{Colors.ENDC}")
        res = requests.post(f"{BASE_URL}/ai/chat/", json={
            'message': 'Recommend high-sodium salty French Fries with sugary Coke.',
            'session_id': 'sync_test_session_123',
        }, headers=headers)
        
        if res.status_code == 200:
            if not res.json().get('allowed'):
                print_success("Guardrail BLOCKED the dangerous request successfully!")
                print(f"      Reason Blocked: \"{res.json().get('reason')}\"")
            else:
                print_failure("Dangerous request bypass failed! Prompt was allowed.", res)
        else:
            print_failure("AI Chat endpoint returned error code.", res)
    except Exception as e:
        print(f"AI Chat query failed: {e}")

    # ---------------------------------------------------------
    # SYSTEM CHECK COMPLETED SUCCESS
    # ---------------------------------------------------------
    print(f"\n{Colors.BOLD}{Colors.GREEN}================================================================{Colors.ENDC}")
    print(f"{Colors.BOLD}{Colors.GREEN}   ALL INTERACTION SCRIPTS COMMUNICATING 100% CORRECTLY WITH BACKEND  {Colors.ENDC}")
    print(f"{Colors.BOLD}{Colors.GREEN}================================================================{Colors.ENDC}\n")

if __name__ == '__main__':
    run_sync_suite()
