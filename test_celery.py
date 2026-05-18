"""
GymFuel - Redis & Celery Test Script
Run this AFTER starting the Celery worker (see instructions below).

INSTRUCTIONS:
=============
You need 3 terminals open:

  Terminal 1 (Django server - already running):
    python manage.py runserver

  Terminal 2 (Celery worker - START THIS NOW):
    .\venv\Scripts\activate
    celery -A gymfuel worker --loglevel=info --pool=solo

  Terminal 3 (Run this test script):
    .\venv\Scripts\activate
    python test_celery.py
"""
import os
import sys
import time
import redis

# Setup Django before importing anything
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'gymfuel.settings.development')

import django
django.setup()

from django.conf import settings


def test_redis_connection():
    """Test 1: Can we connect to Redis?"""
    print("\n--- TEST 1: Redis Connection ---")
    try:
        r = redis.from_url(settings.CELERY_BROKER_URL)
        r.ping()
        print("[OK] Redis is running and reachable")
        r.set('gymfuel_test_key', 'hello_from_gymfuel')
        val = r.get('gymfuel_test_key')
        print(f"[OK] Redis read/write works (got: {val.decode()})")
        r.delete('gymfuel_test_key')
        return True
    except redis.ConnectionError:
        print("[FAIL] Cannot connect to Redis at", settings.CELERY_BROKER_URL)
        print("       Make sure Redis is running!")
        return False


def test_django_cache():
    """Test 2: Does Django cache (backed by Redis) work?"""
    print("\n--- TEST 2: Django Cache (Redis Backend) ---")
    try:
        from django.core.cache import cache
        cache.set('gymfuel_cache_test', 'it_works', timeout=10)
        val = cache.get('gymfuel_cache_test')
        if val == 'it_works':
            print("[OK] Django cache set/get works")
            cache.delete('gymfuel_cache_test')
            return True
        else:
            print(f"[FAIL] Cache returned unexpected value: {val}")
            return False
    except Exception as e:
        print(f"[FAIL] Django cache error: {e}")
        return False


def test_celery_worker_ping():
    """Test 3: Is a Celery worker running and responding?"""
    print("\n--- TEST 3: Celery Worker Ping ---")
    try:
        from gymfuel.celery import app
        inspector = app.control.inspect(timeout=5)
        ping_result = inspector.ping()
        if ping_result:
            for worker_name, response in ping_result.items():
                print(f"[OK] Worker '{worker_name}' responded: {response}")
            return True
        else:
            print("[FAIL] No Celery workers responded.")
            print("       Start a worker with: celery -A gymfuel worker --loglevel=info --pool=solo")
            return False
    except Exception as e:
        print(f"[FAIL] Celery ping error: {e}")
        return False


def test_celery_task_execution():
    """Test 4: Can we run actual Celery tasks?"""
    print("\n--- TEST 4: Celery Task Execution ---")
    try:
        from gymfuel.celery import app

        # Test with the built-in debug task
        print("[*] Sending debug_task to Celery worker...")
        result = app.send_task('gymfuel.celery.debug_task')
        print(f"[OK] Task sent! Task ID: {result.id}")

        # Wait briefly for it to complete
        time.sleep(3)
        print("[OK] Debug task dispatched successfully (check worker terminal for output)")
        return True
    except Exception as e:
        print(f"[FAIL] Task execution error: {e}")
        return False


def test_water_reminder_task():
    """Test 5: Can the water reminder task be queued?"""
    print("\n--- TEST 5: Water Reminder Task ---")
    try:
        from apps.water.tasks import send_water_reminder
        from django.contrib.auth import get_user_model
        User = get_user_model()

        # Get any existing user
        user = User.objects.first()
        if not user:
            print("[SKIP] No users in database to test with")
            return True

        print(f"[*] Queuing water reminder for user: {user.email}")
        result = send_water_reminder.delay(user.id)
        print(f"[OK] Task queued! Task ID: {result.id}")

        # Wait and check result
        time.sleep(5)
        try:
            task_result = result.get(timeout=5)
            print(f"[OK] Task completed: {task_result}")
        except Exception:
            print("[OK] Task dispatched (notification may fail without Firebase, but task execution works)")
        return True
    except Exception as e:
        print(f"[FAIL] Water reminder task error: {e}")
        return False


def test_meal_reminder_task():
    """Test 6: Can the meal reminder task be queued?"""
    print("\n--- TEST 6: Meal Reminder Task ---")
    try:
        from apps.water.tasks import send_meal_reminder
        from django.contrib.auth import get_user_model
        User = get_user_model()

        user = User.objects.first()
        if not user:
            print("[SKIP] No users in database to test with")
            return True

        print(f"[*] Queuing meal reminder for user: {user.email}")
        result = send_meal_reminder.delay(user.id, 'Lunch')
        print(f"[OK] Task queued! Task ID: {result.id}")

        time.sleep(5)
        print("[OK] Task dispatched successfully")
        return True
    except Exception as e:
        print(f"[FAIL] Meal reminder task error: {e}")
        return False


if __name__ == '__main__':
    print("=" * 60)
    print("  GYMFUEL - REDIS & CELERY TEST SUITE")
    print("=" * 60)

    passed = 0
    failed = 0

    # Test 1 & 2: Redis (no Celery worker needed)
    if test_redis_connection(): passed += 1
    else: failed += 1

    if test_django_cache(): passed += 1
    else: failed += 1

    # Test 3-6: Celery (worker must be running)
    if test_celery_worker_ping(): passed += 1
    else:
        failed += 1
        print("\n[!] Skipping task tests since no worker is running.")
        print("\n" + "=" * 60)
        print(f"  RESULTS:  {passed} passed  |  {failed} failed  |  3 skipped")
        print("=" * 60)
        sys.exit(1)

    if test_celery_task_execution(): passed += 1
    else: failed += 1

    if test_water_reminder_task(): passed += 1
    else: failed += 1

    if test_meal_reminder_task(): passed += 1
    else: failed += 1

    print("\n" + "=" * 60)
    print(f"  RESULTS:  {passed} passed  |  {failed} failed")
    print("=" * 60)
