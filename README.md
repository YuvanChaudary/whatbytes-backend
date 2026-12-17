# WhatBytes Healthcare Backend

A modular, secure RESTful backend API for managing healthcare accounts, patient records, doctor profiles, and patient-doctor assignments, built with **Django**, **Django REST Framework (DRF)**, and **PostgreSQL**.

> **Current Stage:** Phase 5 (Patient–Doctor Mapping APIs) complete. All core backend modules (Accounts, Patients, Doctors, Mappings) are implemented and verified against PostgreSQL.

---

## Technology Stack

- **Language:** Python 3.15
- **Web Framework:** Django 6.1.4
- **API Framework:** Django REST Framework 3.18.3
- **Authentication:** `djangorestframework-simplejwt` 5.5.1 (JWT)
- **Database:** PostgreSQL (via `psycopg[binary]`)
- **Environment Management:** `python-dotenv`

---

## Project Architecture

```text
whatbytes-backend/
├── config/                 # Django project settings, root URLs, ASGI/WSGI, validators, health check
│   ├── asgi.py
│   ├── settings.py
│   ├── tests.py
│   ├── urls.py
│   ├── validators.py
│   ├── views.py
│   └── wsgi.py
├── accounts/               # Custom email-based User model, registration, login, and JWT auth
│   ├── migrations/
│   ├── admin.py
│   ├── apps.py
│   ├── managers.py
│   ├── models.py
│   ├── serializers.py
│   ├── tests.py
│   ├── urls.py
│   └── views.py
├── patients/               # Patient model, serializers, CRUD views, and ownership tests
│   ├── migrations/
│   ├── admin.py
│   ├── apps.py
│   ├── models.py
│   ├── serializers.py
│   ├── tests.py
│   ├── urls.py
│   └── views.py
├── doctors/                # Doctor model, serializers, CRUD views, and ownership tests
│   ├── migrations/
│   ├── admin.py
│   ├── apps.py
│   ├── models.py
│   ├── serializers.py
│   ├── tests.py
│   ├── urls.py
│   └── views.py
├── mappings/               # Patient-doctor mapping model, serializers, endpoints, and tests
│   ├── migrations/
│   ├── admin.py
│   ├── apps.py
│   ├── models.py
│   ├── serializers.py
│   ├── tests.py
│   ├── urls.py
│   └── views.py
├── postman/                # Postman Collection v2.1 and local environment template
│   ├── WhatBytes_Healthcare_API.postman_collection.json
│   └── WhatBytes_Healthcare_API.postman_environment.json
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

## Authentication & JWT Architecture

- **JWT Library:** `djangorestframework-simplejwt` (`JWTAuthentication`)
- **Default API Policy:** All endpoints require authentication (`IsAuthenticated`) unless explicitly marked `AllowAny` (such as `/api/health/`, `/api/auth/register/`, `/api/auth/login/`, and `/api/auth/token/refresh/`).
- **Token Lifetimes:**
  - Access token: `30 minutes`
  - Refresh token: `7 days`
- **Header Format:** `Authorization: Bearer <access_token>`
- **Security Practices:** Passwords are validated via Django's `AUTH_PASSWORD_VALIDATORS`, hashed using PBKDF2 (`UserManager.create_user`), emails are normalized to lowercase, privileged fields (`is_staff`, `is_superuser`, `is_active`) cannot be set on registration, and failed logins return a generic `401` error without revealing whether an email exists.

---

## Authentication API Endpoints

### 1. Register User

- **Endpoint:** `POST /api/auth/register/`
- **Authentication:** None (`AllowAny`)
- **Request Body:**

```json
{
  "name": "Yuvan Chaudary",
  "email": "yuvan@example.com",
  "password": "StrongPassword123!"
}
```

- **Success Response (`201 Created`):**

```json
{
  "message": "User registered successfully.",
  "user": {
    "id": 1,
    "name": "Yuvan Chaudary",
    "email": "yuvan@example.com"
  }
}
```

### 2. Login (Obtain JWT Tokens)

- **Endpoint:** `POST /api/auth/login/`
- **Authentication:** None (`AllowAny`)
- **Request Body:**

```json
{
  "email": "yuvan@example.com",
  "password": "StrongPassword123!"
}
```

- **Success Response (`200 OK`):**

```json
{
  "access": "<access_token>",
  "refresh": "<refresh_token>"
}
```

### 3. Refresh Access Token

- **Endpoint:** `POST /api/auth/token/refresh/`
- **Authentication:** None (`AllowAny`, requires valid refresh token)
- **Request Body:**

```json
{
  "refresh": "<refresh_token>"
}
```

- **Success Response (`200 OK`):**

```json
{
  "access": "<new_access_token>"
}
```

### 4. Current Authenticated User (Protected)

- **Endpoint:** `GET /api/auth/me/`
- **Authentication:** Required (`Authorization: Bearer <access_token>`)
- **Success Response (`200 OK`):**

```json
{
  "id": 1,
  "name": "Yuvan Chaudary",
  "email": "yuvan@example.com"
}
```

### Using the Bearer Token in Protected Requests

1. Register (`POST /api/auth/register/`) or log in (`POST /api/auth/login/`) to obtain `access` and `refresh` tokens.
2. Send the `access` token in the `Authorization` header on protected requests:

```bash
curl -H "Authorization: Bearer <access_token>" http://127.0.0.1:8000/api/auth/me/
```

3. When the access token expires, request a new one with `POST /api/auth/token/refresh/`.

### Common Error Responses

- **Validation Error (`400 Bad Request`):** Missing/blank fields, invalid email format, duplicate email, or weak password:

```json
{
  "email": ["A user with this email already exists."]
}
```

- **Invalid Login Credentials (`401 Unauthorized`):** Wrong password, unknown email, or inactive account:

```json
{
  "detail": "Invalid email or password."
}
```

- **Missing or Invalid Bearer Token (`401 Unauthorized`):**

```json
{
  "detail": "Authentication credentials were not provided."
}
```

---

## Patient Management Model & Ownership Design

- **Model (`patients.Patient`):** Stored in the `patients` table (`BigAutoField` `id`, `user` ForeignKey to `accounts.User` with `on_delete=models.CASCADE`, `name`, `age`, `gender` (`male`/`female`/`other`), `address`, `phone_number`, `created_at`, `updated_at`).
- **Authentication:** Every `/api/patients/` endpoint requires a valid JWT access token (`Authorization: Bearer <access_token>`).
- **Ownership Enforcement:**
  - `perform_create` automatically sets `user = request.user`; client-supplied `user` values are ignored (`read_only=True`).
  - `get_queryset` filters `Patient.objects.filter(user=request.user)` so users can only list, view, update, or delete their own patient records. Accessing another user's patient ID returns `404 Not Found`.

## Patient Management API Endpoints

| Method | Endpoint | Description | Auth Required |
| --- | --- | --- | --- |
| `POST` | `/api/patients/` | Create a new patient owned by the logged-in user | Yes (Bearer JWT) |
| `GET` | `/api/patients/` | List all patients belonging to the logged-in user | Yes (Bearer JWT) |
| `GET` | `/api/patients/<id>/` | Retrieve details of a specific owned patient | Yes (Bearer JWT) |
| `PUT` | `/api/patients/<id>/` | Fully update an owned patient record | Yes (Bearer JWT) |
| `PATCH` | `/api/patients/<id>/` | Partially update an owned patient record | Yes (Bearer JWT) |
| `DELETE` | `/api/patients/<id>/` | Delete an owned patient record | Yes (Bearer JWT) |

### Create Patient (`POST /api/patients/`)

- **Request Headers:** `Authorization: Bearer <access_token>`
- **Request Body:**

```json
{
  "name": "Aarav Sharma",
  "age": 34,
  "gender": "male",
  "address": "12 MG Road, Bengaluru",
  "phone_number": "+91 98765-43210"
}
```

- **Success Response (`201 Created`):**

```json
{
  "id": 1,
  "user": 1,
  "name": "Aarav Sharma",
  "age": 34,
  "gender": "male",
  "address": "12 MG Road, Bengaluru",
  "phone_number": "+91 98765-43210",
  "created_at": "2026-12-17T01:58:55.912992Z",
  "updated_at": "2026-12-17T01:58:55.913001Z"
}
```

### Partial Update Patient (`PATCH /api/patients/<id>/`)

- **Request Body:**

```json
{
  "age": 35
}
```

- **Success Response (`200 OK`):** Returns the updated patient JSON object.
- **Delete (`DELETE /api/patients/<id>/`):** Returns `204 No Content`.

### Patient Validation & Error Responses

- **Age:** Integer between `1` and `150`.
- **Gender:** Must be `male`, `female`, or `other` (case-insensitive input normalized to lowercase).
- **Phone Number:** `7`–`20` characters containing digits, spaces, hyphens, parentheses, or an optional leading `+`, with `7`–`15` numeric digits.
- **Missing / Invalid Fields (`400 Bad Request`):**

```json
{
  "age": ["Ensure this value is greater than or equal to 1."],
  "gender": ["\"unknown\" is not a valid choice."]
}
```

- **Unauthenticated Request (`401 Unauthorized`):**

```json
{
  "detail": "Authentication credentials were not provided."
}
```

- **Record Not Found or Owned by Another User (`404 Not Found`):**

```json
{
  "detail": "No Patient matches the given query."
}
```

---

## Doctor Management Model & Ownership Design

- **Model (`doctors.Doctor`):** Stored in the `doctors` table (`BigAutoField` `id`, `user` ForeignKey to `accounts.User` with `on_delete=models.CASCADE`, `name`, `specialization`, `email`, `phone_number`, `created_at`, `updated_at`).
- **Database Constraints & Indexes:**
  - `unique_doctor_email_per_user`: Unique constraint on `(user, email)` so each owner cannot add duplicate doctor emails while remaining isolated from other users' records.
  - `doctors_user_spec_idx`: Composite index on `(user, specialization)`.
- **Authentication & Ownership Enforcement:**
  - Every `/api/doctors/` endpoint requires JWT authentication (`Authorization: Bearer <access_token>`).
  - `perform_create` automatically sets `user = request.user`; client-supplied `user` values are ignored (`read_only=True`).
  - `get_queryset` filters `Doctor.objects.filter(user=request.user)` so users cannot view, update, or delete another user's doctor records (`404 Not Found` returned on cross-user access).

## Doctor Management API Endpoints

| Method | Endpoint | Description | Auth Required |
| --- | --- | --- | --- |
| `POST` | `/api/doctors/` | Create a new doctor owned by the logged-in user | Yes (Bearer JWT) |
| `GET` | `/api/doctors/` | List all doctors belonging to the logged-in user | Yes (Bearer JWT) |
| `GET` | `/api/doctors/<id>/` | Retrieve details of a specific owned doctor | Yes (Bearer JWT) |
| `PUT` | `/api/doctors/<id>/` | Fully update an owned doctor record | Yes (Bearer JWT) |
| `PATCH` | `/api/doctors/<id>/` | Partially update an owned doctor record | Yes (Bearer JWT) |
| `DELETE` | `/api/doctors/<id>/` | Delete an owned doctor record | Yes (Bearer JWT) |

### Create Doctor (`POST /api/doctors/`)

- **Request Headers:** `Authorization: Bearer <access_token>`
- **Request Body:**

```json
{
  "name": "Dr. Meera Nair",
  "specialization": "Cardiology",
  "email": "dr.meera@hospital.com",
  "phone_number": "+91 98765-43210"
}
```

- **Success Response (`201 Created`):**

```json
{
  "id": 1,
  "user": 1,
  "name": "Dr. Meera Nair",
  "specialization": "Cardiology",
  "email": "dr.meera@hospital.com",
  "phone_number": "+91 98765-43210",
  "created_at": "2026-12-17T02:05:42.927585Z",
  "updated_at": "2026-12-17T02:05:42.927595Z"
}
```

### Partial Update Doctor (`PATCH /api/doctors/<id>/`)

- **Request Body:**

```json
{
  "specialization": "Neurology"
}
```

- **Success Response (`200 OK`):** Returns the updated doctor JSON object.
- **Delete (`DELETE /api/doctors/<id>/`):** Returns `204 No Content`.

### Doctor Validation & Error Responses

- **Name:** Required, non-blank after trimming whitespace.
- **Specialization:** `2`–`120` characters starting with a letter using alphabetic/punctuation text (`^[A-Za-z][A-Za-z\s\-&/,.]{1,119}$`).
- **Email:** Valid email format, normalized to lowercase, unique per owner.
- **Phone Number:** `7`–`20` characters containing digits, spaces, hyphens, parentheses, or an optional leading `+`, with `7`–`15` numeric digits.
- **Validation Error (`400 Bad Request`):**

```json
{
  "specialization": ["Specialization must be 2-120 characters starting with a letter and using valid text characters."],
  "email": ["You already have a doctor with this email."]
}
```

- **Unauthenticated Request (`401 Unauthorized`):**

```json
{
  "detail": "Authentication credentials were not provided."
}
```

- **Record Not Found or Owned by Another User (`404 Not Found`):**

```json
{
  "detail": "No Doctor matches the given query."
}
```

---

## Patient–Doctor Mapping Model & Ownership Design

- **Model (`mappings.PatientDoctorMapping`):** Stored in `patient_doctor_mappings` (`BigAutoField` `id`, `patient` ForeignKey to `patients.Patient` with `related_name="doctor_mappings"` and `on_delete=models.CASCADE`, `doctor` ForeignKey to `doctors.Doctor` with `related_name="patient_mappings"` and `on_delete=models.CASCADE`, `created_at`).
- **Database Constraints & Indexes:**
  - `unique_patient_doctor_mapping`: `UniqueConstraint` on `(patient, doctor)` preventing duplicate assignments at the database level.
  - `mappings_patient_created_idx`: Index on `(patient, created_at)`.
- **Security & Ownership Enforcement:**
  - Every `/api/mappings/` endpoint requires JWT authentication (`Authorization: Bearer <access_token>`).
  - On `POST /api/mappings/`, both `patient` and `doctor` querysets are scoped to `request.user` so cross-user assignments are rejected with `400 Bad Request` without leaking another user's IDs.
  - All read and delete queries filter by `patient__user=request.user` and `doctor__user=request.user` using `select_related("patient", "doctor")`.
  - Deleting a mapping removes only the `PatientDoctorMapping` record; the `Patient` and `Doctor` records remain untouched.

## Patient–Doctor Mapping API Endpoints

| Method | Endpoint | Description | Auth Required |
| --- | --- | --- | --- |
| `POST` | `/api/mappings/` | Assign an owned doctor to an owned patient | Yes (Bearer JWT) |
| `GET` | `/api/mappings/` | List all mappings belonging to the authenticated user | Yes (Bearer JWT) |
| `GET` | `/api/mappings/<patient_id>/` | List all doctor assignments for a specific owned patient | Yes (Bearer JWT) |
| `DELETE` | `/api/mappings/<id>/` | Remove a specific mapping without deleting patient or doctor | Yes (Bearer JWT) |

### 1. Assign Doctor to Patient (`POST /api/mappings/`)

- **Request Headers:** `Authorization: Bearer <access_token>`
- **Request Body:**

```json
{
  "patient": 1,
  "doctor": 2
}
```

- **Success Response (`201 Created`):**

```json
{
  "id": 1,
  "patient": 1,
  "doctor": 2,
  "patient_details": {
    "id": 1,
    "name": "Aarav Sharma",
    "age": 34,
    "gender": "male",
    "phone_number": "+91 98765-43210"
  },
  "doctor_details": {
    "id": 2,
    "name": "Dr. Meera Nair",
    "specialization": "Cardiology",
    "email": "dr.meera@hospital.com",
    "phone_number": "+91 98765-43210"
  },
  "created_at": "2026-12-17T02:14:06.698461Z"
}
```

### 2. List All Mappings (`GET /api/mappings/`) & By Patient (`GET /api/mappings/<patient_id>/`)

```bash
curl -H "Authorization: Bearer <access_token>" http://127.0.0.1:8000/api/mappings/
curl -H "Authorization: Bearer <access_token>" http://127.0.0.1:8000/api/mappings/1/
```

- **Success Response (`200 OK`):** Returns a JSON list of mapping objects (`id`, `patient`, `doctor`, `patient_details`, `doctor_details`, `created_at`).

### 3. Remove Mapping (`DELETE /api/mappings/<id>/`)

```bash
curl -X DELETE -H "Authorization: Bearer <access_token>" http://127.0.0.1:8000/api/mappings/1/
```

- **Success Response (`204 No Content`):** Deletes only the mapping record.

### Mapping Validation, Duplicate & Error Responses

- **Duplicate Assignment (`400 Bad Request`):** Enforced both in `MappingCreateSerializer` and by PostgreSQL `unique_patient_doctor_mapping`:

```json
{
  "non_field_errors": ["This doctor is already assigned to the patient."]
}
```

- **Missing, Invalid, or Cross-User Patient/Doctor ID (`400 Bad Request`):**

```json
{
  "patient": ["Invalid pk \"3\" - object does not exist."]
}
```

- **Unauthenticated Request (`401 Unauthorized`):**

```json
{
  "detail": "Authentication credentials were not provided."
}
```

- **Patient or Mapping Not Found / Owned by Another User (`404 Not Found`):**

```json
{
  "detail": "No Patient matches the given query."
}
```

---

## Postman API Testing

A complete Postman Collection v2.1 and matching environment template are included in the `postman/` directory:

- **Collection:** `postman/WhatBytes_Healthcare_API.postman_collection.json` (24 requests across 5 folders)
- **Environment:** `postman/WhatBytes_Healthcare_API.postman_environment.json`

### 1. Start PostgreSQL and Django

Ensure `.env` is configured and start PostgreSQL and the Django server from the project root:

**Windows (PowerShell or CMD):**

```powershell
docker compose up -d db
.venv\Scripts\python.exe manage.py migrate
.venv\Scripts\python.exe manage.py runserver
```

*(In PowerShell you can also run `.\.venv\Scripts\python.exe manage.py runserver`; in CMD `.venv\Scripts\python.exe manage.py runserver` works directly without activation.)*

To verify the automated Django test suite against PostgreSQL:

```powershell
.venv\Scripts\python.exe manage.py test
```

### 2. Import the Collection and Environment into Postman

1. Open **Postman** and click **Import**.
2. Import **`postman/WhatBytes_Healthcare_API.postman_collection.json`**.
3. Click **Import** again and import **`postman/WhatBytes_Healthcare_API.postman_environment.json`**.

### 3. Select the Imported Environment

1. In the top-right environment dropdown in Postman, select **`WhatBytes Healthcare Local Environment`**.
2. Confirm `base_url` is set to `http://127.0.0.1:8000` (with empty initial `access_token`, `refresh_token`, `patient_id`, `doctor_id`, and `mapping_id` variables).

### 4. Register and Log In

1. Open folder **B. Authentication** and run **`Register User`** (`POST /api/auth/register/`). A pre-request script generates a fresh unique email automatically so repeated runs succeed with `201 Created`.
2. Run **`Login User`** (`POST /api/auth/login/`).

### 5. How JWT Tokens Are Automatically Managed

- **`Login User`** extracts `access` and `refresh` from the `200 OK` JSON response and saves them to the environment variables `access_token` and `refresh_token`.
- **`Refresh Access Token`** (`POST /api/auth/token/refresh/`) sends `{"refresh": "{{refresh_token}}"}` and automatically updates `access_token` with the newly issued token.
- The collection uses **Bearer Token** authentication (`{{access_token}}`) at the collection level, so all protected endpoints (`GET /api/auth/me/`, Patients, Doctors, and Mappings) receive `Authorization: Bearer <access_token>` automatically, while public endpoints and `401` negative tests explicitly use `No Auth`.

### 6. Test Patient CRUD

Open folder **C. Patient Management**:
1. Run **`List Patients - Unauthorized (Expect 401)`** to confirm unauthenticated requests are rejected.
2. Run **`Create Patient`** (`POST /api/patients/`) — its post-response script saves the returned `id` into `{{patient_id}}`.
3. Run **`List Patients`**, **`Get Patient Details`**, **`Full Update Patient (PUT)`**, **`Partial Update Patient (PATCH)`**, and **`Delete Patient`**.

### 7. Test Doctor CRUD

Open folder **D. Doctor Management**:
1. Run **`Create Doctor`** (`POST /api/doctors/`) — its pre-request script generates a unique doctor email and its post-response script saves the returned `id` into `{{doctor_id}}`.
2. Run **`List Doctors`**, **`Get Doctor Details`**, **`Full Update Doctor (PUT)`**, **`Partial Update Doctor (PATCH)`**, and **`Delete Doctor`**.

### 8. Test Patient–Doctor Mappings

Open folder **E. Patient-Doctor Mapping**:
1. Run **`Assign Doctor to Patient`** (`POST /api/mappings/`) — saves the created mapping ID to `{{mapping_id}}`.
2. Run **`Assign Duplicate Mapping (Expect 400)`** to verify duplicate assignments are rejected (`400 Bad Request`).
3. Run **`List All Mappings`** (`GET /api/mappings/`) and **`Get Doctors Assigned to Patient`** (`GET /api/mappings/{{patient_id}}/`).
4. Run **`Remove Mapping`** (`DELETE /api/mappings/{{mapping_id}}/`) to verify `204 No Content`.

### 9. Run the Complete Collection

1. Click the **`WhatBytes Healthcare Backend API`** collection in Postman and choose **Run** (Collection Runner).
2. Ensure **`WhatBytes Healthcare Local Environment`** is selected in the top-right dropdown and click **Run WhatBytes Healthcare Backend API**.
3. All 24 requests execute in order (`A` -> `E`) with automated assertions. If `Delete Patient` and `Delete Doctor` ran in folders `C` and `D`, the pre-request script on `Assign Doctor to Patient` automatically ensures a live patient and doctor exist before creating the mapping.

---

## Verification Commands

```bash
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py migrate
python manage.py test accounts
python manage.py test patients
python manage.py test doctors
python manage.py test mappings
python manage.py test
```

---

## Current Implementation Status

| Module / Feature | Status | Notes |
| --- | --- | --- |
| Project initialization (`config`) | Completed | Django 6.1.4 + DRF 3.18.3 |
| Core apps (`accounts`, `patients`, `doctors`, `mappings`) | Completed | App scaffolds registered |
| Custom `User` model (`accounts.User`) | Completed | Email login (`USERNAME_FIELD = "email"`), `name`, `UserManager`, initial migration |
| PostgreSQL & `.env` configuration | Completed | Configured via `python-dotenv`, `psycopg[binary]`, and Docker Compose |
| Health-check endpoint (`GET /api/health/`) | Completed | Returns JSON health status |
| Authentication & JWT APIs (`/api/auth/register/`, `/api/auth/login/`, `/api/auth/token/refresh/`, `/api/auth/me/`) | Completed | SimpleJWT `Bearer` auth, validation, PostgreSQL integration tests |
| Patient CRUD APIs (`/api/patients/`) | Completed | `Patient` model, validation, owner isolation, PostgreSQL tests |
| Doctor CRUD APIs (`/api/doctors/`) | Completed | `Doctor` model, per-owner email uniqueness, validation, owner isolation, PostgreSQL tests |
| Patient-Doctor Mapping APIs (`/api/mappings/`) | Completed | `PatientDoctorMapping` model, unique `(patient, doctor)` constraint, ownership checks, PostgreSQL tests |
