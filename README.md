# GymFuel AI — Backend API

![Django](https://img.shields.io/badge/Django-4.2-092E20?style=for-the-badge&logo=django)
![Python](https://img.shields.io/badge/Python-3.11-3776AB?style=for-the-badge&logo=python)
![LangChain](https://img.shields.io/badge/LangChain-0.2-1C3C3C?style=for-the-badge&logo=langchain)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-15-4169E1?style=for-the-badge&logo=postgresql)
![Redis](https://img.shields.io/badge/Redis-7-DC382D?style=for-the-badge&logo=redis)
![Celery](https://img.shields.io/badge/Celery-5.3-37814A?style=for-the-badge&logo=celery)
![Firebase](https://img.shields.io/badge/Firebase_FCM-11-FFCA28?style=for-the-badge&logo=firebase)

**Django REST API powering GymFuel AI — intelligent fitness tracking with LLM-powered meal coaching, RAG-based local pricing, and scheduled push notifications.**

---

## Features

- **JWT Authentication with Email OTP** — register, login, email verification, and password reset via one-time passwords
- **LLM-Powered Meal Coach** — LangChain + Anthropic Claude Haiku pipeline for personalised meal suggestions and feedback
- **RAG with ChromaDB** — local Retrieval-Augmented Generation over PKR grocery pricing data using sentence embeddings
- **WebSocket AI Chat** — real-time token streaming via Django Channels for chat-like AI conversations
- **Fitness Tracking** — log meals (with macros), water intake, daily steps; get aggregated dashboard summaries
- **User Profiles & Phases** — multi-step profile creation with CUTTING / BULKING / MAINTENANCE phase tracking
- **Celery + Redis Task Queue** — async background processing (AI prompts, weekly aggregates)
- **Celery Beat Scheduler** — automated daily water reminders, calorie resets, and weekly summaries
- **Firebase Cloud Messaging** — register device tokens, schedule push notifications, FCM health checks
- **PostgreSQL Data Models** — relational integrity with migrations for all app entities

---

## Tech Stack

| Layer | Technology |
|---|---|
| **Framework** | Django 4.2, Django REST Framework 3.15 |
| **Language** | Python 3.11 |
| **Database** | PostgreSQL 15 |
| **Cache / Broker** | Redis 7 |
| **Task Queue** | Celery 5.3 + Celery Beat |
| **AI / LLM** | LangChain 0.2, Anthropic Claude Haiku, HuggingFace Llama 3 |
| **Vector Store** | ChromaDB 0.5 + Sentence Transformers |
| **Auth** | Simple JWT, Email OTP |
| **Real-time** | Django Channels + Daphne |
| **Push Notifications** | Firebase Cloud Messaging (Admin SDK) |
| **ASGI Server** | Daphne 4.1 |

---

## API Overview

All endpoints are prefixed with `/api/v1/` and require JWT Bearer auth (except register, login, and password reset).

### Authentication

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/auth/register/` | Register a new account |
| `POST` | `/auth/login/` | Obtain JWT access & refresh tokens |
| `POST` | `/auth/refresh/` | Refresh an expired access token |
| `POST` | `/auth/logout/` | Blacklist the refresh token |
| `GET` | `/auth/me/` | Get the authenticated user's details |
| `POST` | `/auth/verify-email/request/` | Request email verification OTP |
| `POST` | `/auth/verify-email/` | Verify email with OTP |
| `POST` | `/auth/password-reset/request/` | Request password reset OTP |
| `POST` | `/auth/password-reset/` | Confirm password reset with OTP |

### Profile

| Method | Endpoint | Description |
|---|---|---|
| `GET` `/PUT` | `/profile/` | Retrieve or update user profile |
| `POST` | `/profile/create/` | Create a multi-step fitness profile |
| `POST` | `/profile/phase/` | Update fitness phase (cutting / bulking / maintenance) |
| `GET` | `/profile/phase/history/` | Phase change history |
| `GET` | `/profile/dashboard/` | Aggregated daily dashboard |

### Meals

| Method | Endpoint | Description |
|---|---|---|
| `GET` `POST` | `/meals/` | List or log meals |
| `GET` `PUT` `DELETE` | `/meals/<id>/` | Meal detail, update, or delete |
| `POST` | `/meals/save-ai/` | Save an AI-suggested meal |
| `GET` | `/meals/summary/` | Today's nutritional totals |

### Water

| Method | Endpoint | Description |
|---|---|---|
| `GET` `POST` | `/water/` | List or log water intake |
| `DELETE` | `/water/<id>/` | Delete a water log entry |
| `GET` | `/water/summary/` | Today's water total |
| `GET` `PUT` | `/water/reminder-settings/` | Manage hydration reminders |

### Steps

| Method | Endpoint | Description |
|---|---|---|
| `GET` `POST` | `/steps/` | List or log steps |
| `GET` | `/steps/today/` | Today's step count |

### AI Engine

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/ai/chat/` | Send a message to the LLM coach (REST) |
| `GET` | `/ai/sessions/` | List chat sessions |
| `GET` | `/ai/sessions/<id>/` | Chat session detail |
| `POST` | `/ai/memory/clear/` | Clear conversation memory |
| `WS` | `/ws/ai_engine/chat/` | WebSocket for real-time AI chat streaming |

### Notifications

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/notifications/device/register/` | Register device FCM token |
| `POST` | `/notifications/device/deregister/` | Deregister device FCM token |
| `GET` | `/notifications/health/` | FCM configuration health check |
| `POST` | `/notifications/test/` | Send a test push notification |
| `GET` | `/notifications/tokens/` | List registered device tokens |

### Utility

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/healthz` | Health check (returns `{"status": "ok"}`) |
| `GET` | `/admin/` | Django Admin interface |

---

## Quick Start

### Prerequisites

- Python 3.11+
- PostgreSQL 15+
- Redis 7+
- Git

### Setup

```bash
# Clone the repository
git clone https://github.com/your-org/gymfuel-backend.git
cd gymfuel-backend

# Create and activate a virtual environment
python -m venv venv
.\venv\Scripts\activate     # Windows
source venv/bin/activate    # macOS / Linux

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env        # then edit .env with your values

# Create the database
psql -U postgres -c "CREATE DATABASE gymfuel_db;"
psql -U postgres -c "CREATE USER gymfuel_user WITH PASSWORD 'gymfuel123';"
psql -U postgres -c "GRANT ALL PRIVILEGES ON DATABASE gymfuel_db TO gymfuel_user;"

# Run migrations
python manage.py migrate

# Create a superuser
python manage.py createsuperuser

# Start Redis (Docker)
docker run -d -p 6379:6379 redis:7
```

### Run Services

```bash
# Terminal 1 — Django server
python manage.py runserver

# Terminal 2 — Celery worker
celery -A gymfuel worker --loglevel=info --pool=solo

# Terminal 3 — Celery Beat scheduler
celery -A gymfuel beat --loglevel=info --scheduler django_celery_beat.schedulers:DatabaseScheduler
```

### Run Tests

```bash
python test_api.py           # API endpoint tests
python test_ai_engine.py     # AI engine & ChromaDB tests
python test_celery.py        # Celery task tests
python test_dashboard.py     # Dashboard aggregation tests
```

---

## Environment Variables

```ini
# Django
SECRET_KEY=your-super-secret-key-here
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

# Database
DB_NAME=gymfuel_db
DB_USER=gymfuel_user
DB_PASSWORD=yourpassword
DB_HOST=localhost
DB_PORT=5432

# Redis
REDIS_URL=redis://localhost:6379/0

# Anthropic (Claude Haiku meal coach)
ANTHROPIC_API_KEY=sk-ant-your_key_here

# Firebase (for push notifications)
FIREBASE_CREDENTIALS_PATH=firebase_credentials.json

# JWT
JWT_ACCESS_TOKEN_LIFETIME_MINUTES=60
JWT_REFRESH_TOKEN_LIFETIME_DAYS=7

# Email / OTP
EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=your-gmail-address@gmail.com
EMAIL_HOST_PASSWORD=your-google-app-password
DEFAULT_FROM_EMAIL=your-gmail-address@gmail.com
```

---

## Project Structure

```
gymfuel_backend/
├── apps/
│   ├── accounts/          # Registration, JWT auth, email OTP
│   ├── ai_engine/         # LangChain RAG pipeline, WebSocket chat
│   ├── meals/             # Meal logging, nutritional summaries
│   ├── notifications/     # FCM device registration, push scheduling
│   ├── profiles/          # User profiles, fitness phases, dashboards
│   ├── steps/             # Step logging and daily totals
│   └── water/             # Water intake, reminder settings
├── gymfuel/
│   ├── settings/          # Django settings (base, dev, prod)
│   ├── celery.py          # Celery app configuration
│   ├── urls.py            # Root URL configuration
│   └── wsgi.py / asgi.py  # WSGI & ASGI entry points
├── .env.example           # Environment variable template
├── manage.py              # Django management script
├── requirements.txt       # Python dependencies
├── render.yaml            # Render deployment config
└── build.sh               # Deployment build script
```

---

## License

MIT
