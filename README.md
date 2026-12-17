# WhatBytes Healthcare Backend

A modular, secure RESTful backend API for managing healthcare accounts, patient records, doctor profiles, and patient-doctor assignments, built with **Django**, **Django REST Framework (DRF)**, and **PostgreSQL**.

> **Current Stage:** Phase 1 (Project Foundation) complete. Authentication, Patients, Doctors, and Mappings APIs are pending for subsequent phases.

---

## Technology Stack

- **Language:** Python 3.15
- **Web Framework:** Django 6.1.4
- **API Framework:** Django REST Framework 3.18.3
- **Database:** PostgreSQL (via `psycopg[binary]`)
- **Environment Management:** `python-dotenv`
- **Planned (Phase 2+):** `djangorestframework-simplejwt` for JWT authentication

---

## Project Architecture

```text
whatbytes-backend/
├── config/                 # Django project settings, root URLs, ASGI/WSGI, health check
│   ├── asgi.py
│   ├── settings.py
│   ├── tests.py
│   ├── urls.py
│   ├── views.py
│   └── wsgi.py
├── accounts/               # Custom email-based User model, manager, and admin
│   ├── migrations/
│   ├── admin.py
│   ├── apps.py
│   ├── managers.py
│   └── models.py
├── patients/               # Patient domain app (models/APIs pending)
│   ├── migrations/
│   └── apps.py
├── doctors/                # Doctor domain app (models/APIs pending)
│   ├── migrations/
│   └── apps.py
├── mappings/               # Patient-doctor mapping app (models/APIs pending)
│   ├── migrations/
│   └── apps.py
├── .env.example            # Template for environment variables
├── .gitignore
├── docker-compose.yml      # Local PostgreSQL container with persistent volume
├── LICENSE
├── manage.py
├── README.md
└── requirements.txt
```

---

## Prerequisites

- **Python** (3.12+ recommended; developed on Python 3.15.2)
- **PostgreSQL** (14+ recommended) — either via **Docker / Docker Compose** or a local PostgreSQL installation
- **Git**

---

## Local Setup Instructions

### 1. Clone the repository

```bash
git clone https://github.com/YuvanChaudary/whatbytes-backend.git
cd whatbytes-backend
```

### 2. Create and activate a Python virtual environment

**Windows (PowerShell):**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

*(If `python` resolves to a Windows Store alias, use `py -m venv .venv`.)*

**macOS / Linux:**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Copy `.env.example` to `.env` and fill in your local values:

**Windows (PowerShell):**

```powershell
Copy-Item .env.example .env
```

**macOS / Linux:**

```bash
cp .env.example .env
```

Update `.env` with your configuration:

```env
SECRET_KEY=replace-with-a-secure-random-secret-key
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1
TIME_ZONE=UTC

DB_NAME=whatbytes_healthcare
DB_USER=whatbytes_user
DB_PASSWORD=your_secure_password
DB_HOST=localhost
DB_PORT=5432
```

> **Security Note:** Never commit `.env` or real credentials to version control. `.env` is excluded via `.gitignore`.

### 5. Start PostgreSQL locally

#### Option A: Docker Compose (Recommended)

Ensure **Docker Desktop** (or the Docker daemon) is running, then start PostgreSQL using the credentials from `.env`:

```bash
docker compose up -d --wait
```

This creates the `whatbytes_healthcare` database and `whatbytes_user` role automatically on first start, using a persistent named volume (`postgres_data`).

Verify database readiness:

```bash
docker compose exec db pg_isready -U whatbytes_user -d whatbytes_healthcare
```

To stop the container without deleting database data, run `docker compose stop` (never use `docker compose down -v` unless you intentionally want to wipe the volume).

#### Option B: Native PostgreSQL Installation

1. Install PostgreSQL from [postgresql.org](https://www.postgresql.org/download/) and ensure the PostgreSQL service is running on port `5432`.
2. Open `psql` as the `postgres` superuser and create the database and user matching `.env`:

```sql
CREATE DATABASE whatbytes_healthcare;
CREATE USER whatbytes_user WITH PASSWORD 'your_secure_password';
ALTER ROLE whatbytes_user SET client_encoding TO 'utf8';
ALTER ROLE whatbytes_user SET default_transaction_isolation TO 'read committed';
ALTER ROLE whatbytes_user SET timezone TO 'UTC';
GRANT ALL PRIVILEGES ON DATABASE whatbytes_healthcare TO whatbytes_user;
\c whatbytes_healthcare
GRANT ALL ON SCHEMA public TO whatbytes_user;
```

### 6. Run database migrations

Once PostgreSQL is running and `.env` is configured, apply the initial migrations (including the custom `accounts.User` model):

```bash
python manage.py check
python manage.py migrate
```

To create an admin superuser (uses `email` and `name`):

```bash
python manage.py createsuperuser
```

### 7. Start the development server

```bash
python manage.py runserver
```

> **Note:** `manage.py runserver` checks migration status against PostgreSQL on startup, so PostgreSQL must be running before starting the server.

---

## Health-Check Endpoint

Confirm that Django and DRF are running:

- **Endpoint:** `GET /api/health/`
- **Authentication:** None (`AllowAny`)
- **Sample Response (`200 OK`):**

```json
{
  "status": "healthy",
  "message": "Healthcare API is running"
}
```

> This endpoint verifies that the Django + DRF application layer is running; it does not perform a live PostgreSQL query.

---

## Verification Commands

```bash
python manage.py check
python manage.py test config
```

---

## Current Implementation Status

| Module / Feature | Status | Notes |
| --- | --- | --- |
| Project initialization (`config`) | Completed | Django 6.1.4 + DRF 3.18.3 |
| Core apps (`accounts`, `patients`, `doctors`, `mappings`) | Completed | App scaffolds registered |
| Custom `User` model (`accounts.User`) | Completed | Email login (`USERNAME_FIELD = "email"`), `name`, `UserManager`, initial migration |
| PostgreSQL & `.env` configuration | Completed | Configured via `python-dotenv` and `psycopg[binary]` |
| Health-check endpoint (`GET /api/health/`) | Completed | Returns JSON health status |
| Authentication APIs (`/api/auth/register/`, `/api/auth/login/`, JWT) | Pending | Scheduled for Phase 2 |
| Patient CRUD APIs (`/api/patients/`) | Pending | Scheduled for later phase |
| Doctor CRUD APIs (`/api/doctors/`) | Pending | Scheduled for later phase |
| Patient-Doctor Mapping APIs (`/api/mappings/`) | Pending | Scheduled for later phase |
