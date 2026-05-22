"""
Comprehensive Render API smoke test for GymFuel.

Default login:
  email: ibbi@gmail.com
  password: shano123

Usage:
  python test_render_all_apis.py
  python test_render_all_apis.py --email user@example.com --password pass123
  python test_render_all_apis.py --include-ai --include-notification-send --timeout 120
"""
import argparse
import sys
from datetime import date

import requests
from requests import RequestException


DEFAULT_BASE_URL = "https://backend-gymfuel-2.onrender.com/api/v1"
DEFAULT_EMAIL = "ibbi@gmail.com"
DEFAULT_PASSWORD = "shano123"


class ApiTester:
    def __init__(self, base_url, timeout):
        self.base_url = base_url.rstrip("/")
        self.root_url = self.base_url.replace("/api/v1", "")
        self.timeout = timeout
        self.session = requests.Session()
        self.access = None
        self.refresh = None
        self.passed = 0
        self.failed = 0

    def _url(self, path):
        return f"{self.base_url}{path}"

    def _headers(self):
        if not self.access:
            return {}
        return {"Authorization": f"Bearer {self.access}"}

    def record(self, ok, method, path, status=None, body=None, note=None):
        label = "OK" if ok else "FAIL"
        status_text = str(status) if status is not None else "ERR"
        print(f"[{label}] {method:<6} {path:<42} {status_text}")
        if note:
            print(f"       {note}")
        if not ok and body:
            print(f"       {body[:600]}")
        if ok:
            self.passed += 1
        else:
            self.failed += 1
        return ok

    def request(self, method, path, expected=(200,), auth=True, **kwargs):
        url = self._url(path)
        headers = kwargs.pop("headers", {})
        if auth:
            headers.update(self._headers())
        try:
            res = self.session.request(
                method,
                url,
                headers=headers,
                timeout=self.timeout,
                **kwargs,
            )
        except RequestException as exc:
            self.record(False, method, path, body=str(exc))
            return None

        ok = res.status_code in expected
        body = res.text.strip()
        self.record(ok, method, path, status=res.status_code, body=body)
        return res

    def health(self):
        try:
            res = self.session.get(f"{self.root_url}/healthz", timeout=self.timeout)
        except RequestException as exc:
            self.record(False, "GET", "/healthz", body=str(exc))
            return False
        return self.record(res.status_code == 200, "GET", "/healthz", res.status_code, res.text)

    def login(self, email, password):
        res = self.request(
            "POST",
            "/auth/login/",
            expected=(200,),
            auth=False,
            json={"email": email, "password": password},
        )
        if not res or res.status_code != 200:
            return False
        data = res.json()
        self.access = data.get("access")
        self.refresh = data.get("refresh")
        if not self.access:
            self.record(False, "TOKEN", "/auth/login/", body="Login succeeded but no access token was returned.")
            return False
        return True

    def auth_tests(self):
        self.request("GET", "/auth/me/")
        if self.refresh:
            refreshed = self.request("POST", "/auth/refresh/", json={"refresh": self.refresh})
            if refreshed and refreshed.status_code == 200:
                data = refreshed.json()
                self.access = data.get("access", self.access)
                self.refresh = data.get("refresh", self.refresh)

    def profile_tests(self):
        self.request("GET", "/profile/", expected=(200, 404))
        self.request("GET", "/profile/dashboard/", expected=(200, 400, 404))
        self.request(
            "POST",
            "/profile/create/",
            expected=(200, 201, 400),
            json={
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
                "allergens": [],
            },
        )
        self.request("POST", "/profile/phase/", expected=(200, 400, 404), json={"phase": "cutting"})
        self.request("GET", "/profile/phase/history/", expected=(200, 404))

    def meal_tests(self):
        created_id = None
        create = self.request(
            "POST",
            "/meals/",
            expected=(200, 201, 400),
            json={
                "meal_name": "API Smoke Test Meal",
                "protein_g": 45.5,
                "carbs_g": 40.0,
                "fats_g": 10.5,
                "calories": 450,
                "cost_pkr": 350,
            },
        )
        if create and create.status_code in (200, 201):
            created_id = create.json().get("id")

        self.request("GET", "/meals/")
        self.request("GET", "/meals/summary/")
        self.request(
            "POST",
            "/meals/save-ai/",
            expected=(200, 201, 400),
            json={
                "ai_data": {
                    "meal_name": "AI Test Bowl",
                    "macros": {"protein_g": 50, "carbs_g": 30, "fats_g": 12, "calories": 420},
                    "total_cost_pkr": 400,
                    "ingredients": [],
                    "instructions": ["Mix ingredients."],
                    "preparation_time_minutes": 15,
                }
            },
        )
        if created_id:
            self.request("GET", f"/meals/{created_id}/")
            self.request("DELETE", f"/meals/{created_id}/", expected=(200, 204))

    def water_tests(self):
        created_id = None
        create = self.request("POST", "/water/", expected=(200, 201, 400), json={"amount_ml": 500})
        if create and create.status_code in (200, 201):
            created_id = create.json().get("id")
        self.request("GET", "/water/")
        self.request("GET", "/water/summary/")
        self.request("GET", "/water/reminder-settings/")
        self.request(
            "PUT",
            "/water/reminder-settings/",
            expected=(200, 400),
            json={
                "water_reminder_interval_hours": 2,
                "meal_reminder_times": ["08:00", "13:00", "19:00"],
                "notifications_enabled": True,
            },
        )
        if created_id:
            self.request("DELETE", f"/water/{created_id}/", expected=(200, 204))

    def step_tests(self):
        self.request(
            "POST",
            "/steps/",
            expected=(200, 201, 400),
            json={"step_count": 6500, "date": date.today().isoformat(), "source": "manual"},
        )
        self.request("GET", "/steps/")
        self.request("GET", "/steps/today/")

    def ai_tests(self, include_ai):
        self.request("GET", "/ai/sessions/")
        self.request("POST", "/ai/memory/clear/", expected=(200, 400))
        if include_ai:
            self.request(
                "POST",
                "/ai/chat/",
                expected=(200, 400, 500),
                json={"message": "Suggest me a high-protein lunch under PKR 400"},
            )
        else:
            print("[SKIP] POST   /ai/chat/                                  use --skip-ai")

    def notification_tests(self, include_send):
        token = f"fcm_smoke_test_{date.today().isoformat()}"
        self.request("GET", "/notifications/health/", expected=(200, 500))
        self.request("GET", "/notifications/tokens/")
        self.request(
            "POST",
            "/notifications/device/register/",
            expected=(200, 201, 400),
            json={"token": token, "platform": "android"},
        )
        if include_send:
            self.request(
                "POST",
                "/notifications/test/",
                expected=(200, 400, 500),
                json={"title": "Smoke test", "body": "Testing notification endpoint"},
            )
        else:
            print("[SKIP] POST   /notifications/test/                    use --include-notification-send")
        self.request(
            "DELETE",
            "/notifications/device/deregister/",
            expected=(200, 404),
            json={"token": token},
        )

    def logout(self):
        if self.refresh:
            self.request("POST", "/auth/logout/", expected=(200, 400), json={"refresh": self.refresh})


def main():
    parser = argparse.ArgumentParser(description="Test all GymFuel backend API groups on Render.")
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL)
    parser.add_argument("--email", default=DEFAULT_EMAIL)
    parser.add_argument("--password", default=DEFAULT_PASSWORD)
    parser.add_argument("--timeout", type=int, default=120)
    parser.add_argument("--include-ai", action="store_true", help="Include AI endpoint tests.")
    parser.add_argument("--skip-ai", action="store_true", help="Skip AI endpoint tests.")
    parser.add_argument("--include-notification-send", action="store_true")
    args = parser.parse_args()

    tester = ApiTester(args.base_url, args.timeout)

    print("=" * 70)
    print("GymFuel Render Full API Test")
    print("=" * 70)
    print(f"Base URL: {args.base_url}")
    print(f"Email:    {args.email}")
    print()

    if not tester.health():
        print("\nHealth check failed. Render may still be waking up or the service is unhealthy.")
        return 1
    if not tester.login(args.email, args.password):
        print("\nLogin failed. Check credentials, email verification, and Render logs.")
        return 1

    print("\n--- Auth ---")
    tester.auth_tests()
    print("\n--- Profile ---")
    tester.profile_tests()
    print("\n--- Meals ---")
    tester.meal_tests()
    print("\n--- Water ---")
    tester.water_tests()
    print("\n--- Steps ---")
    tester.step_tests()
    print("\n--- AI ---")
    include_ai = True
    if args.skip_ai:
        include_ai = False
    tester.ai_tests(include_ai)
    print("\n--- Notifications ---")
    tester.notification_tests(args.include_notification_send)
    print("\n--- Logout ---")
    tester.logout()

    print()
    print("=" * 70)
    print(f"Passed: {tester.passed} | Failed: {tester.failed}")
    print("=" * 70)
    return 0 if tester.failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
