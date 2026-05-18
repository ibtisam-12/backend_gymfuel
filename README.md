# 🏋️‍♂️ GymFuel AI — Core Backend System

Welcome to the **GymFuel AI Backend**. This is a premium, robust, high-performance web API built using **Django REST Framework (DRF)**. It functions as the core engine powering the GymFuel AI ecosystem, orchestrating diet logs, hydration habits, step counters, localized grocery pricing budgets, and an advanced local RAG chat system.

The system is fully integrated with **Celery** for asynchronous background tasks, **Redis** as a broker, **PostgreSQL** for relational persistence, and **ChromaDB** as a vector database driving Retrieval-Augmented Generation (RAG) through **LangChain** and **HuggingFace (Llama 3)**.

---

## 🏗️ Architecture & Component Stack

```mermaid
graph TD
    Client[React Native App] -->|HTTPS REST| DRF[Django REST Framework]
    Client -->|WebSockets| Channels[Django Channels / Chat]
    DRF -->|ORM| Postgres[(PostgreSQL Database)]
    DRF -->|Queue Tasks| Redis[(Redis Broker)]
    Redis -->|Execute| Celery[Celery Worker & Beat]
    DRF -->|RAG / Prompt| LangChain[LangChain Pipeline]
    LangChain -->|Embedding Query| Chroma[(ChromaDB Vector Store)]
    LangChain -->|Inference| HF[HuggingFace API / Llama 3]
```

*   **Core API Layer:** Django REST Framework + JWT Authentication (Simple JWT).
*   **Real-time Layer:** Django Channels + WebSockets for streaming AI chat tokens.
*   **Asynchronous Engine:** Celery Workers & Celery Beat (scheduled push notifications & weekly aggregates).
*   **Cache & Message Broker:** Redis.
*   **Vector Engine:** ChromaDB + SentenceTransformers (local food pricing index).
*   **AI Engine:** LangChain + HuggingFace Inference API (Llama 3 8B Instruct).
*   **Push Notifications:** Firebase Cloud Messaging (FCM).

---

## 📋 Prerequisites

Before starting, ensure you have the following installed on your machine:
1.  **Python 3.11+** (Verify with `python --version`)
2.  **PostgreSQL 15+** (Running locally or inside a container)
3.  **Redis 7+** (Required for Celery task queuing)
4.  **Docker Desktop** (Recommended for running Redis seamlessly on Windows)
5.  **Git** (For cloning the repository)

---

## 🚀 Step-by-Step Local Setup & Execution Guide

### 1️⃣ Clone the Repository & Initialize Directory
Open your terminal (PowerShell, Command Prompt, or Git Bash) and run:
```bash
git clone <your-repository-url>
cd gymfuel_backend
```

### 2️⃣ Create & Activate a Virtual Environment
A virtual environment ensures that the backend libraries remain isolated.

*   **PowerShell (Recommended):**
    ```powershell
    python -m venv venv
    .\venv\Scripts\Activate.ps1
    ```
*   **Windows Command Prompt (CMD):**
    ```cmd
    python -m venv venv
    .\venv\Scripts\activate.bat
    ```
*   **macOS / Linux:**
    ```bash
    python3 -m venv venv
    source venv/bin/activate
    ```

### 3️⃣ Install Project Dependencies
With your virtual environment active, run the following to install all Python packages:
```bash
pip install -r requirements.txt
```

### 4️⃣ Configure Environment Variables
Copy the template `.env.example` file to create your active configuration:
```bash
# Windows PowerShell
Copy-Item .env.example .env

# macOS / Linux / CMD
cp .env.example .env
```
Open your newly created `.env` file and set the correct values. It should look like this:
```ini
SECRET_KEY=django-insecure-local-dev-key-change-in-production
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1,*

# PostgreSQL Database Configuration
DB_NAME=gymfuel_db
DB_USER=gymfuel_user
DB_PASSWORD=gymfuel123
DB_HOST=localhost
DB_PORT=5432

# Redis Broker URL (required for Celery)
REDIS_URL=redis://localhost:6379/0

# HuggingFace (for Llama 3 Chat Engine)
HUGGINGFACE_API_TOKEN=hf_your_token_here

# Firebase (for FCM push notifications)
FIREBASE_CREDENTIALS_PATH=firebase_credentials.json

# JWT Lifetime Settings
JWT_ACCESS_TOKEN_LIFETIME_MINUTES=60
JWT_REFRESH_TOKEN_LIFETIME_DAYS=7
```

### 5️⃣ Provision the PostgreSQL Database
Create a database and credentials matching your `.env` configuration. Open your PostgreSQL command line tool (`psql`) or PgAdmin and run:
```sql
CREATE DATABASE gymfuel_db;
CREATE USER gymfuel_user WITH PASSWORD 'gymfuel123';
ALTER ROLE gymfuel_user SET client_encoding TO 'utf8';
ALTER ROLE gymfuel_user SET default_transaction_isolation TO 'read committed';
ALTER ROLE gymfuel_user SET timezone TO 'UTC';
GRANT ALL PRIVILEGES ON DATABASE gymfuel_db TO gymfuel_user;
```

### 6️⃣ Initialize and Migrate Database Schema
Run Django migrations to construct the database tables:
```bash
python manage.py migrate
```

### 7️⃣ Create an Administrative Superuser
To access the Django Admin interface (`http://localhost:8000/admin/`), generate an admin account:
```bash
python manage.py createsuperuser
```

### 8️⃣ Run a Local Redis Instance
Redis acts as our queue broker. You can spin up a container instantly using Docker:
```bash
docker run -d -p 6379:6379 redis:7
```
*(If you are running Linux/WSL, you can instead run `sudo systemctl start redis`).*

---

## 🏃‍♂️ Running the Services

To run the complete GymFuel AI system, you must start **three distinct processes** in separate terminal windows (with your `venv` active in each):

### 📺 Process 1: Django REST API Server
Starts the primary web service running on `http://127.0.0.1:8000/`.
```bash
python manage.py runserver
```

### ⚙️ Process 2: Celery Worker
Runs the worker thread that executes background tasks (e.g. processing AI prompts, syncing data).

> ⚠️ **Windows Gotcha:** Windows does not support Unix-style process-forking. To run the Celery worker on Windows, you **MUST** specify a concurrency pool using one of the following commands:

*   **Option A: Solo Pool (Built-in & Simplest)**
    Perfect for basic development and testing:
    ```bash
    celery -A gymfuel worker --loglevel=info --pool=solo
    ```

*   **Option B: Eventlet Pool (Concurrent / High Performance)**
    Recommended for production or advanced multi-tasking testing:
    ```bash
    pip install eventlet
    celery -A gymfuel worker --loglevel=info -P eventlet
    ```

*   **For macOS / Linux:**
    ```bash
    celery -A gymfuel worker --loglevel=info
    ```

### ⏱️ Process 3: Celery Beat (Periodic Tasks Scheduler)
Triggers daily/weekly status summaries, water reminders, and calorie resets automatically.
```bash
celery -A gymfuel beat --loglevel=info --scheduler django_celery_beat.schedulers:DatabaseScheduler
```

---

## 🧪 Verification and Testing

You can verify the backend installation by running the automated testing suite. Ensure your `venv` is active and run:

*   **Test all endpoints:**
    ```bash
    python test_api.py
    ```
*   **Test the AI engine & ChromaDB integration:**
    ```bash
    python test_ai_engine.py
    ```
*   **Test Celery background workers:**
    ```bash
    python test_celery.py
    ```
*   **Test dashboard aggregation APIs:**
    ```bash
    python test_dashboard.py
    ```

---

## 🛰️ API Endpoint Reference Sheet

All requests require JWT Authentication via a Bearer Token in the `Authorization` header (`Authorization: Bearer <your_token>`), except for registration and login.

| Category | Method | Endpoint | Description |
| :--- | :--- | :--- | :--- |
| **Authentication** | `POST` | `/api/v1/auth/register/` | Register a new GymFuel user account |
| **Authentication** | `POST` | `/api/v1/auth/login/` | Log in and receive Access & Refresh tokens |
| **Profile** | `POST` | `/api/v1/profile/create/` | Create a 7-step fitness profile (dob, height, weight) |
| **Profile** | `POST` | `/api/v1/profile/phase/` | Update user fitness phase (`CUTTING`/`BULKING`/`MAINTENANCE`) |
| **Dashboard** | `GET` | `/api/v1/profile/dashboard/` | Aggregated dashboard: steps, water, meals & budget |
| **Meals** | `POST` | `/api/v1/meals/` | Manually log a meal with calories & macros |
| **Meals** | `GET` | `/api/v1/meals/summary/` | Get current nutritional totals for today |
| **Water** | `POST` | `/api/v1/water/` | Log water intake in milliliters (`amount_ml`) |
| **Water** | `PUT` | `/api/v1/water/reminder-settings/` | Toggle notifications, set start/end and intervals |
| **Steps** | `POST` | `/api/v1/steps/` | Log total steps count |
| **Steps** | `GET` | `/api/v1/steps/today/` | Fetch step counts recorded today |
| **AI Chat** | `POST` | `/api/v1/ai/chat/` | Send standard REST chat message to Llama 3 engine |
| **AI Chat** | `GET` | `/api/v1/ai/sessions/` | Fetch active chat session history |
| **Push** | `POST` | `/api/v1/notifications/device/register/` | Register device token for Firebase Cloud Messaging |

> 💡 **Tip:** A comprehensive Postman guide with ready-to-use JSON bodies is available in the root folder under [postman_api_guide.md](file:///c:/Users/IBBI/Desktop/gym%20fuel/gymfuel_backend/postman_api_guide.md).

---

## 📱 Mobile Frontend Integration Quick-Start

When connecting your mobile app (React Native / Flutter) to this local backend:

1.  **Configure Network Host:** Inside your emulator or physical device, `localhost` points to the mobile device itself. You must fetch your computer's local IP address (`ipconfig` in Windows or `ifconfig` in macOS/Linux) and set your API base URL to match:
    ```javascript
    const HOST_IP = "192.168.10.5"; // Replace with your computer's actual local IPv4
    export const API_BASE_URL = `http://${HOST_IP}:8000/api/v1`;
    export const WS_BASE_URL = `ws://${HOST_IP}:8000/ws`;
    ```
2.  **WebSockets for AI Chat:** For real-time streaming text (typing animation), connect your client directly to `${WS_BASE_URL}/ai_engine/chat/` using standard WebSocket connections.

> 💡 **More Info:** Consult [MOBILE_INTEGRATION_GUIDE.md](file:///c:/Users/IBBI/Desktop/gym%20fuel/gymfuel_backend/MOBILE_INTEGRATION_GUIDE.md) in the project root for advanced network debugging.
