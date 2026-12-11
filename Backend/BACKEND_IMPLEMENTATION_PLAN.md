# Senior Sathi – Backend Phased Implementation Plan

**Package**: ₹8,500 Advanced Standard Package  
**Stack**: Python 3.11+, FastAPI, PostgreSQL, SQLAlchemy 2.x, Alembic, Pydantic v2, Pytest  
**Frontend Stack**: React 18 + TypeScript + Tailwind CSS + Vite  

---

## 1. Architectural Blueprint & Directory Layout

The backend follows clean layered architecture with clear separation of concerns:
```
Backend/
├── app/
│   ├── api/
│   │   └── v1/
│   │       ├── endpoints/
│   │       │   ├── auth.py             # Login, register, forgot-password, me, logout
│   │       │   ├── users.py            # Profile update, password change, reset demo
│   │       │   ├── health.py           # Check-ins, symptoms, body map, analytics
│   │       │   ├── medications.py      # Prescriptions, daily doses, dose status
│   │       │   ├── aura.py             # Conversations, messages, draft confirmation
│   │       │   ├── reports.py          # Document upload, lab value extraction, OCR
│   │       │   ├── appointments.py     # Doctor visits, reminders, cancellations
│   │       │   └── emergency.py        # Emergency directory, SOS dispatch, event logs
│   │       └── router.py               # Combined API v1 APIRouter
│   ├── core/
│   │   ├── config.py                   # Pydantic-settings environment configuration
│   │   ├── database.py                 # SQLAlchemy 2.x engine, SessionLocal, get_db
│   │   └── security.py                 # Passlib bcrypt hashing, PyJWT token creation & decoding
│   ├── models/
│   │   ├── base.py                     # Declarative Base with mapped_column helpers
│   │   ├── user.py                     # User, UserPreferences, Caregiver, Doctor
│   │   ├── health.py                   # HealthCheckIn, Symptom
│   │   ├── medication.py               # Medication, MedicationDose
│   │   ├── report.py                   # MedicalReport, ExtractedLabValue
│   │   ├── appointment.py              # Appointment
│   │   ├── emergency.py                # EmergencyContact, EmergencyEvent
│   │   └── aura.py                     # ChatConversation, ChatMessage
│   ├── schemas/
│   │   ├── base.py                     # CamelModel (Pydantic v2 alias_generator = to_camel)
│   │   ├── user.py                     # User schemas, Auth tokens, Profile update
│   │   ├── health.py                   # Check-in schemas, Symptom schemas, Analytics
│   │   ├── medication.py               # Medication & Dose schemas
│   │   ├── report.py                   # MedicalReport & LabValue schemas
│   │   ├── appointment.py              # Appointment schemas
│   │   ├── emergency.py                # Contact & SOS event schemas
│   │   └── aura.py                     # Conversation & ChatMessage schemas
│   ├── services/
│   │   ├── auth_service.py             # Auth & user credential logic
│   │   ├── health_service.py           # Check-in metrics & analytics calculations
│   │   ├── medication_service.py       # Dose scheduling & stock deduction
│   │   ├── aura_service.py             # Clinical conversation logic & draft extraction
│   │   ├── report_service.py           # Report storage, OCR parser, range validator
│   │   └── emergency_service.py        # SOS alert notification dispatcher
│   └── main.py                         # FastAPI app factory, CORS, exception handlers
├── alembic/
│   ├── env.py
│   ├── script.py.mako
│   └── versions/
├── tests/
│   ├── conftest.py                     # Fixtures: in-memory DB engine, TestClient, test user
│   ├── test_auth.py
│   ├── test_health.py
│   ├── test_medications.py
│   ├── test_aura.py
│   ├── test_reports.py
│   ├── test_appointments.py
│   └── test_emergency.py
├── .env.example
├── alembic.ini
├── requirements.txt
└── pyproject.toml
```

---

## 2. Phased Batch Roadmap

### Batch 1: Core Architecture, Database Engine & Authentication System
- **Focus**: Repository foundation, database engine, migrations, user models, password hashing, and token authentication.
- **APIs Implemented**:
  - `POST /api/v1/auth/register`
  - `POST /api/v1/auth/login`
  - `POST /api/v1/auth/forgot-password`
  - `GET /api/v1/auth/me`
  - `POST /api/v1/auth/logout`
  - `PUT /api/v1/users/profile`
  - `POST /api/v1/users/change-password`
  - `POST /api/v1/dev/reset-demo`
- **Database Tables**: `users`, `user_preferences`, `caregivers`, `doctors`
- **Migrations**: `001_initial_auth_and_users.py`
- **Seed Data**: Baseline demo senior "Demo User" with son "Caregiver Example" as primary caregiver.
- **Test Suite**: `test_auth.py` covering registration, phone/email login, invalid credentials, JWT token lifecycle, profile updates.

---

### Batch 2: Daily Health Check-Ins, Symptoms & Interactive Body Map
- **Focus**: Vital signs logging, pain scale tracking, anatomical region integration, and longitudinal wellness analytics.
- **APIs Implemented**:
  - `GET /api/v1/health/check-ins`
  - `POST /api/v1/health/check-ins`
  - `GET /api/v1/health/symptoms`
  - `POST /api/v1/health/symptoms`
  - `PATCH /api/v1/health/symptoms/{id}`
  - `POST /api/v1/health/symptoms/{id}/resolve`
  - `DELETE /api/v1/health/symptoms/{id}`
  - `GET /api/v1/health/analytics?period=7d|30d|90d`
- **Database Tables**: `health_checkins`, `symptoms`
- **Migrations**: `002_health_and_symptoms.py`
- **Key Logic**:
  - Idempotent daily check-in storage on `(user_id, date, time_of_day)`.
  - Analytics calculation computing adherence percentage, average sleep, pain score trends, and clinical highlights.
- **Test Suite**: `test_health.py` covering check-in creation, duplicate prevention, symptom status transitions, analytics aggregation.

---

### Batch 3: Medication Management, Dose Scheduling & Stock Compliance
- **Focus**: Prescription schedules, diurnal dose slots (morning, afternoon, evening, night), status marking, and stock decrements.
- **APIs Implemented**:
  - `GET /api/v1/medications`
  - `POST /api/v1/medications`
  - `PATCH /api/v1/medications/{id}`
  - `DELETE /api/v1/medications/{id}`
  - `GET /api/v1/medications/doses/today`
  - `POST /api/v1/medications/doses/{id}/status`
- **Database Tables**: `medications`, `medication_doses`
- **Migrations**: `003_medications_and_doses.py`
- **Key Logic**:
  - Auto-generation of daily doses for active prescriptions based on `scheduled_times`.
  - Inventory decrement when marking a dose `taken`.
  - Refill threshold warning flag when `current_stock <= refill_threshold`.
- **Test Suite**: `test_medications.py` covering prescription CRUD, daily timeline query, adherence status updates, inventory deductions.

---

### Batch 4: Aura AI Clinical Companion & Conversational Intelligence
- **Focus**: Multi-turn clinical conversation, message persistence, clinical keyword extraction, and structured draft generation.
- **APIs Implemented**:
  - `GET /api/v1/aura/conversations`
  - `GET /api/v1/aura/conversations/{id}/messages`
  - `POST /api/v1/aura/conversations/{id}/messages`
  - `POST /api/v1/aura/messages/{id}/confirm-draft`
- **Database Tables**: `chat_conversations`, `chat_messages`
- **Migrations**: `004_aura_chat.py`
- **Key Logic**:
  - Provider-agnostic LLM client interface with pluggable rules-based fallback matching `mockDb.ts` behavior.
  - Keeps `LLM_PROVIDER`, `LLM_MODEL`, `LLM_API_KEY`, `LLM_BASE_URL` empty in `.env.example`.
  - `confirm-draft` endpoint atomically marks message draft `confirmed` and creates a verified record in the `symptoms` table.
- **Test Suite**: `test_aura.py` covering conversation retrieval, message sending, clinical intent draft extraction, draft confirmation flow.

---

### Batch 5: AI Medical Report Analyzer & OCR Lab Extraction
- **Focus**: Multipart report upload, lab value extraction, clinical reference range evaluation, and out-of-range flagging.
- **APIs Implemented**:
  - `GET /api/v1/reports`
  - `POST /api/v1/reports/upload`
  - `PATCH /api/v1/reports/{id}`
  - `DELETE /api/v1/reports/{id}`
- **Database Tables**: `medical_reports`, `extracted_lab_values`
- **Migrations**: `005_reports_and_lab_values.py`
- **Key Logic**:
  - Multipart/form-data upload handling with file type and size validation (max 10MB).
  - Diagnostic biomarker evaluation (e.g. HbA1c > 7.0 flagged high, Total Cholesterol > 200 flagged high).
  - Raw OCR text editor synchronization with extracted values.
- **Test Suite**: `test_reports.py` covering file upload, OCR simulation, reference range thresholding, report edits.

---

### Batch 6: Appointments & Emergency SOS Dispatch Network
- **Focus**: Doctor consultations, upcoming/completed tabs, priority emergency contact directory, and critical SOS broadcast.
- **APIs Implemented**:
  - `GET /api/v1/appointments`
  - `POST /api/v1/appointments`
  - `PATCH /api/v1/appointments/{id}`
  - `DELETE /api/v1/appointments/{id}`
  - `GET /api/v1/emergency/contacts`
  - `POST /api/v1/emergency/contacts`
  - `PATCH /api/v1/emergency/contacts/{id}`
  - `DELETE /api/v1/emergency/contacts/{id}`
  - `POST /api/v1/emergency/sos`
  - `GET /api/v1/emergency/events`
  - `POST /api/v1/emergency/events/{id}/resolve`
- **Database Tables**: `appointments`, `emergency_contacts`, `emergency_events`
- **Migrations**: `006_appointments_and_emergency.py`
- **Key Logic**:
  - Primary contact enforcement (only one contact can have `is_primary = true`).
  - SOS dispatch event logging with automated snapshot of notified contacts.
- **Test Suite**: `test_appointments.py` & `test_emergency.py` covering consultation scheduling, contact CRUD, SOS event lifecycle.

---

## 3. Strict Verification & Quality Rules for Every Batch

1. **Schema Validation**:
   - Every input payload must pass strict Pydantic v2 validation.
   - Every response must include all keys expected by the frontend TypeScript interfaces.
2. **Automated Test Matrix**:
   - Pytest execution for every batch with isolated in-memory SQLite database fixtures.
   - Minimum 95% pass rate required before considering any batch complete.
3. **Realistic Verification Requests**:
   - Actual curl / httpx requests with senior healthcare test payloads executed against the live API.
   - HTTP status codes, response headers, and JSON payloads logged in detail.
4. **Documentation**:
   - `BACKEND_PROGRESS.md` updated at the end of every batch with exact files, tables, commands, passed tests, and known limitations.
   - User approval requested before beginning the next batch.

