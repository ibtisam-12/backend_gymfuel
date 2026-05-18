# GymFuel AI — Backend Setup Guide

## Prerequisites
- Python 3.11+
- PostgreSQL 15+
- Redis 7+
- pip / virtualenv

---

## 1. Clone & Environment Setup

```bash
git clone <your-repo>
cd gymfuel_backend

python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

pip install -r requirements.txt
```

---

## 2. PostgreSQL Setup

```bash
sudo -u postgres psql

CREATE DATABASE gymfuel_db;
CREATE USER gymfuel_user WITH PASSWORD 'yourpassword';
ALTER ROLE gymfuel_user SET client_encoding TO 'utf8';
ALTER ROLE gymfuel_user SET default_transaction_isolation TO 'read committed';
ALTER ROLE gymfuel_user SET timezone TO 'UTC';
GRANT ALL PRIVILEGES ON DATABASE gymfuel_db TO gymfuel_user;
\q
```

---

## 3. Environment Variables

```bash
cp .env.example .env
# Edit .env with your actual values
```

---

## 4. Django Setup

```bash
python manage.py migrate
python manage.py createsuperuser
python manage.py collectstatic --noinput
```

---

## 5. Run Redis (required for Celery)

```bash
# Using Docker:
docker run -d -p 6379:6379 redis:7

# Or install locally:
sudo apt install redis-server
sudo systemctl start redis
```

---

## 6. Run Development Server

```bash
# Terminal 1 — Django
python manage.py runserver

# Terminal 2 — Celery Worker
celery -A gymfuel worker --loglevel=info

# Terminal 3 — Celery Beat (scheduled tasks)
celery -A gymfuel beat --loglevel=info --scheduler django_celery_beat.schedulers:DatabaseScheduler
```

---

## 7. API Base URL

```
http://localhost:8000/api/v1/
```

All endpoints require JWT Bearer token except `/auth/register/` and `/auth/login/`.

---

## File Structure

```
gymfuel_backend/
├── gymfuel/                    # Django project (settings, urls, celery)
│   ├── __init__.py
│   ├── settings/
│   │   ├── base.py
│   │   ├── development.py
│   │   └── production.py
│   ├── urls.py
│   ├── celery.py
│   └── wsgi.py
│
├── apps/
│   ├── accounts/               # User auth, JWT, registration
│   ├── profiles/               # UserProfile, health data, onboarding
│   ├── ai_engine/              # LangChain + LLM pipeline
│   ├── meals/                  # MealLog, diet tracking
│   ├── water/                  # WaterLog, reminders
│   ├── steps/                  # StepLog, pedometer data
│   └── notifications/          # FCM/APNs push notifications
│
├── manage.py
├── requirements.txt
├── .env.example
└── SETUP.md
```
