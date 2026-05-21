"""
Login-based Render API smoke test.

Defaults:
  email: ibbi@gmail.com
  password: shano123

Override credentials:
  python test_render_login.py --email user@example.com --password pass123

Run write checks too:
  python test_render_login.py --write
"""
import argparse
import sys
from datetime import date

import requests
from requests import RequestException


DEFAULT_BASE_URL = "https://backend-gymfuel-2.onrender.com/api/v1"
DEFAULT_EMAIL = "ibbi@gmail.com"
DEFAULT_PASSWORD = "shano123"
TIMEOUT = 45


def print_result(method, path, response):
    ok = 200 <= response.status_code < 300
    label = "OK" if ok else "FAIL"
    print(f"[{label}] {method:<4} {path:<38} {response.status_code}")
    if not ok:
        body = response.text.strip()
        print(body[:500] if body else "<empty response>")
    return ok


def print_request_error(method, path, error):
    print(f"[FAIL] {method:<4} {path:<38} request error")
    print(str(error))


def request(session, method, base_url, path, token=None, **kwargs):
    headers = kwargs.pop("headers", {})
    timeout = kwargs.pop("timeout", TIMEOUT)
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return session.request(
        method,
        f"{base_url}{path}",
        headers=headers,
        timeout=timeout,
        **kwargs,
    )


def main():
    parser = argparse.ArgumentParser(description="Test deployed GymFuel API using login credentials.")
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL)
    parser.add_argument("--email", default=DEFAULT_EMAIL)
    parser.add_argument("--password", default=DEFAULT_PASSWORD)
    parser.add_argument("--timeout", default=TIMEOUT, type=int)
    parser.add_argument("--write", action="store_true", help="Run POST/PUT checks that create test data.")
    args = parser.parse_args()

    session = requests.Session()
    base_url = args.base_url.rstrip("/")

    print("=" * 60)
    print("GymFuel Render Login Smoke Test")
    print("=" * 60)
    print(f"Base URL: {base_url}")
    print(f"Email:    {args.email}")
    print()

    try:
        health = session.get(base_url.replace("/api/v1", "") + "/healthz", timeout=args.timeout)
        print_result("GET", "/healthz", health)
    except RequestException as exc:
        print_request_error("GET", "/healthz", exc)
        print("Render free services can take a while to wake. Run again in 1-2 minutes.")
        return 1

    try:
        login = request(
            session,
            "POST",
            base_url,
            "/auth/login/",
            json={"email": args.email, "password": args.password},
            timeout=args.timeout,
        )
    except RequestException as exc:
        print_request_error("POST", "/auth/login/", exc)
        print("Check Render logs for this exact request. A login timeout usually means the server is stuck on DB/auth work.")
        return 1

    if not print_result("POST", "/auth/login/", login):
        return 1

    data = login.json()
    access = data.get("access")
    refresh = data.get("refresh")
    if not access:
        print("[FAIL] Login response did not include an access token.")
        print(data)
        return 1

    checks = [
        ("GET", "/auth/me/", None),
        ("GET", "/profile/", None),
        ("GET", "/profile/dashboard/", None),
        ("GET", "/meals/", None),
        ("GET", "/meals/summary/", None),
        ("GET", "/water/", None),
        ("GET", "/water/summary/", None),
        ("GET", "/water/reminder-settings/", None),
        ("GET", "/steps/", None),
        ("GET", "/steps/today/", None),
        ("GET", "/ai/sessions/", None),
        ("GET", "/notifications/health/", None),
        ("GET", "/notifications/tokens/", None),
    ]

    passed = 1
    failed = 0
    for method, path, payload in checks:
        try:
            res = request(session, method, base_url, path, token=access, json=payload, timeout=args.timeout)
        except RequestException as exc:
            print_request_error(method, path, exc)
            failed += 1
            continue
        if print_result(method, path, res):
            passed += 1
        else:
            failed += 1

    if args.write:
        write_checks = [
            ("POST", "/water/", {"amount_ml": 250}),
            ("POST", "/steps/", {"step_count": 1000, "date": date.today().isoformat(), "source": "manual"}),
            (
                "POST",
                "/meals/",
                {
                    "meal_name": "Render Smoke Test Meal",
                    "protein_g": 25,
                    "carbs_g": 30,
                    "fats_g": 8,
                    "calories": 300,
                    "cost_pkr": 250,
                },
            ),
        ]
        print("\n--- Write Checks ---")
        for method, path, payload in write_checks:
            try:
                res = request(session, method, base_url, path, token=access, json=payload, timeout=args.timeout)
            except RequestException as exc:
                print_request_error(method, path, exc)
                failed += 1
                continue
            if print_result(method, path, res):
                passed += 1
            else:
                failed += 1

    if refresh:
        try:
            logout = request(
                session,
                "POST",
                base_url,
                "/auth/logout/",
                token=access,
                json={"refresh": refresh},
                timeout=args.timeout,
            )
        except RequestException as exc:
            print_request_error("POST", "/auth/logout/", exc)
            failed += 1
        else:
            if print_result("POST", "/auth/logout/", logout):
                passed += 1
            else:
                failed += 1

    print()
    print("=" * 60)
    print(f"Passed: {passed} | Failed: {failed}")
    print("=" * 60)
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
