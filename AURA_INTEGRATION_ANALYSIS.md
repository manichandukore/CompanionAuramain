# Senior Sathi – Aura AI Central Agent Integration Analysis
**Package**: Advanced Standard Package (Senior Citizens Wellness Platform)  
**LLM Engine**: Groq API (`openai/gpt-oss-120b` or configurable, Whisper `whisper-large-v3-turbo`)  
**Architecture Document**: `AURA_INTEGRATION_ANALYSIS.md`  
**Date**: November 2026  
**Status**: 📋 COMPREHENSIVE ARCHITECTURAL AUDIT & SPECIFICATION

---

## 1. Executive Summary

This document establishes the architectural blueprint for integrating **Aura AI** as the centralized, multi-modal conversational intelligence layer across the entire Senior Sathi application. Rather than existing as an isolated text chatbot, Aura will orchestrate data retrieval, clinical draft generation, two-phase action execution, cross-screen navigation, and voice interaction (Groq Whisper STT + Piper TTS) with direct access to all 10 domain modules.

---

## 2. Existing Frontend Architecture

### 2.1 Technology Stack
- **Framework**: React 18.3+ with TypeScript 5.7+
- **Build System**: Vite 6.0+
- **Styling**: Tailwind CSS 3.4+ with custom elder accessibility tokens (`text-[18px]`, `text-[20px]`, high contrast mode, min 44px touch targets)
- **State Management**:
  - `Zustand 5.0+`: Global app state (`useAppStore`), persistent user profile, elder accessibility preferences, toast notifications, SOS modal.
  - `Aura Store (`useAuraStore`)`: Open/closed state, full-screen expansion mode, active conversation turns, speech recognition state, speech synthesis controls.
- **Client Routing**: `React Router v7` with `createBrowserRouter` (`router.tsx`).
- **Data Fetching & Cache**: TanStack React Query v5 + Axios client (`api.ts`) configured with `withCredentials: true` for secure `HttpOnly` cookie-based refresh tokens.

### 2.2 Screen Hierarchy & Operations
| Screen Route | Component | Available Elder & Caregiver Operations |
|---|---|---|
| `/dashboard` | `DashboardPage.tsx` | View vitals summary (BP, glucose, HR), today's doses, 7d adherence gauge, active symptoms, next appointment, SOS trigger button. |
| `/check-in` | `CheckInPage.tsx` | Daily diary entry: mood (great/good/okay/low), sleep hours & quality, energy level, 0–10 pain scale, vitals log, hydration cups, meds confirmation. |
| `/body-map` | `BodyMapPage.tsx` | 26 anatomical regions with SVG views (front/back), log new symptoms with severity/pain type/duration/notes, filter by status, resolve active symptoms. |
| `/medications` | `MedicationsPage.tsx` | Catalog prescribed drugs, view daily diurnal doses (morning/afternoon/evening/night), mark doses taken/missed/skipped, track inventory & refills. |
| `/reports` | `ReportsPage.tsx` | Upload PDF/JPG/PNG diagnostic reports, view extracted lab analytes and reference ranges, review manual flags, edit values, trigger AI explanation. |
| `/analytics` | `AnalyticsPage.tsx` | 7d/30d/90d clinical trends: MAR adherence ratio, sleep vs. pain correlation, mood distribution, symptom frequency, JSON & CSV export. |
| `/appointments` | `AppointmentsPage.tsx` | View scheduled consultations, book new appointments (doctor, specialty, clinic, time), update appointment status, cancel visits. |
| `/emergency` | `EmergencyPage.tsx` | Directory of emergency contacts with primary mutex, trigger manual SOS event, view emergency guidance and national hotlines. |
| `/settings` | `SettingsPage.tsx` | Configure accessibility (font scale, high contrast, TTS), manage emergency caregiver details, update doctor contacts. |
| `/login`, `/register` | `LoginPage.tsx` | Dual-identifier auth (email/phone), JWT token issue, password reset flow. |

### 2.3 Current Aura Floating Assistant
- **Button Component**: `src/components/aura/AuraFloatingButton.tsx` (fixed `bottom-6 right-6`, Senior Sathi primary blue `#285F9C`, 56px touch target, status indicator).
- **Chat Window**: `src/components/aura/AuraChatWindow.tsx` (compact $410\text{px} \times 590\text{px}$, responsive mobile panel, full-screen toggle modal, two-phase pending action cards, audio controls).
- **Global Mount**: `src/components/aura/AuraAssistant.tsx` mounted permanently in `AppLayout.tsx` across all authenticated screens.

---

## 3. Existing Backend Architecture

### 3.1 Technology Stack & Database
- **Framework**: FastAPI 0.110+ on Python 3.11+
- **ORM & Migrations**: SQLAlchemy 2.0 (declarative mapped columns) + Alembic 1.13+
- **Database Engine**: PostgreSQL with automated fallback to SQLite (`senior_sathi.db`) for lightweight testing.
- **Data Validation**: Pydantic v2 with `CamelModel` (`to_camel` alias generator and `populate_by_name = True`).
- **Authentication**: JWT Bearer access token (30-min expiry) + `HttpOnly` rotating refresh token cookie (7-day expiry) with rate limiting (5 attempts per 5 mins).
- **Background Scheduler**: APScheduler (single-worker locking in `Asia/Kolkata` timezone).
- **OCR Engine**: PyMuPDF 2.1+ (digital PDFs) + Tesseract OCR & Pillow (scanned images).

### 3.2 Normalized Database Schema (19 Tables)
1. `users`: Credentials, status, roles.
2. `profiles`: Elder demographics, doctor/caregiver info, accessibility preferences.
3. `conversations`: Chat sessions with titles and snippets.
4. `messages`: Conversational turns with sender (`user`, `aura`, `system`), content, timestamps, and structured drafts.
5. `pending_actions`: Ephemeral action proposals (`symptom`, `appointment`, `medication`, `check_in`, `reminder`) with 15-minute expiration, payload, preview, and confirmation lifecycle (`pending`, `confirmed`, `cancelled`, `expired`).
6. `check_ins`: Idempotent daily vitals and wellness logs per `(user_id, checkin_date, time_of_day)`.
7. `body_regions`: 26 anatomical areas with SVG paths and coordinates.
8. `symptoms`: Symptoms with body region, severity (0–10), pain type, and status (`monitoring`, `attention`, `resolved`).
9. `symptom_history`: Audit trail for symptom status changes and pain progression.
10. `medications`: Prescriptions, dosages, stock, and refill alert thresholds.
11. `schedules`: Diurnal dosage schedule mappings (`morning`, `afternoon`, `evening`, `night`).
12. `doses`: Dose records per date and slot with status (`pending`, `taken`, `missed`, `skipped`).
13. `reports`: Stored document metadata, file paths, upload dates, review status.
14. `report_observations`: Extracted lab metrics (name, value, unit, reference range, status).
15. `appointments`: Doctor visits with date/time, location, specialty, status (`scheduled`, `completed`, `cancelled`).
16. `emergency_contacts`: Caregiver phone contacts with primary mutual exclusivity flag.
17. `sos_events`: Local audit logs of triggered SOS alerts.
18. `reminders`: Timezone-aware scheduled reminders.
19. `notifications`: In-app notification feed with read receipts.
20. `audit_logs`: Patient data modification audit trail.

---

## 4. Existing API Endpoints Catalog

| Domain | Method & Endpoint | Request Schema | Response Schema |
|---|---|---|---|
| **Auth** | `POST /api/v1/auth/login` | `LoginRequest` (email/phone, password) | `TokenResponse` (accessToken, tokenType, user) + Cookie |
| **Auth** | `POST /api/v1/auth/register` | `UserRegisterRequest` | `TokenResponse` + User Profile |
| **Auth** | `POST /api/v1/auth/refresh` | Cookie or Refresh Token | `TokenResponse` |
| **User** | `GET /api/v1/users/me` | Bearer Token | `UserProfileResponse` |
| **User** | `PATCH /api/v1/users/me` | `UserProfileUpdateRequest` | `UserProfileResponse` |
| **User** | `PATCH /api/v1/users/me/preferences` | `UserPreferencesUpdateRequest` | `UserPreferencesResponse` |
| **Dashboard** | `GET /api/v1/dashboard/summary` | Query (`date`) | `DashboardSummaryResponse` (todayCheckIn, doses, adherence, symptoms, appointment) |
| **Check-In** | `GET /api/v1/checkins` | Query (`startDate`, `endDate`) | `List[CheckInResponse]` |
| **Check-In** | `POST /api/v1/checkins` | `CheckInCreateRequest` | `CheckInResponse` |
| **Body Map** | `GET /api/v1/body-regions` | None | `List[BodyRegionResponse]` (26 regions) |
| **Symptoms** | `GET /api/v1/symptoms` | Query (`status`, `bodyRegionId`) | `List[SymptomResponse]` |
| **Symptoms** | `POST /api/v1/symptoms` | `SymptomCreateRequest` | `SymptomResponse` |
| **Symptoms** | `PATCH /api/v1/symptoms/{id}` | `SymptomUpdateRequest` | `SymptomResponse` |
| **Symptoms** | `POST /api/v1/symptoms/{id}/resolve` | None | `SymptomResponse` (status='resolved') |
| **Symptoms** | `DELETE /api/v1/symptoms/{id}` | None | 204 No Content |
| **Medications**| `GET /api/v1/medications` | Query (`isActive`) | `List[MedicationResponse]` |
| **Medications**| `POST /api/v1/medications` | `MedicationCreateRequest` | `MedicationResponse` |
| **Medications**| `PATCH /api/v1/medications/{id}` | `MedicationUpdateRequest` | `MedicationResponse` |
| **Medications**| `DELETE /api/v1/medications/{id}` | None | 204 No Content |
| **Doses** | `GET /api/v1/medication-doses` | Query (`date`, `status`) | `List[DoseResponse]` |
| **Doses** | `PATCH /api/v1/medication-doses/{id}`| `DoseUpdateRequest` (status: taken/missed) | `DoseResponse` (updates inventory) |
| **Reports** | `POST /api/v1/reports` | Multipart (`file`, `title`, `category`) | `ReportResponse` |
| **Reports** | `GET /api/v1/reports` | Query (`category`, `status`) | `List[ReportResponse]` |
| **Reports** | `GET /api/v1/reports/{id}` | None | `ReportResponse` |
| **Reports** | `GET /api/v1/reports/{id}/observations` | None | `List[ReportObservationResponse]` |
| **Reports** | `POST /api/v1/reports/{id}/explain`| None | `ReportExplanationResponse` |
| **Appointments**| `GET /api/v1/appointments` | Query (`status`) | `List[AppointmentResponse]` |
| **Appointments**| `POST /api/v1/appointments` | `AppointmentCreateRequest` | `AppointmentResponse` |
| **Appointments**| `PATCH /api/v1/appointments/{id}`| `AppointmentUpdateRequest` | `AppointmentResponse` |
| **Appointments**| `DELETE /api/v1/appointments/{id}`| None | 204 No Content |
| **Emergency** | `GET /api/v1/emergency-contacts`| None | `List[EmergencyContactResponse]` |
| **Emergency** | `POST /api/v1/emergency-contacts`| `EmergencyContactCreateRequest` | `EmergencyContactResponse` |
| **Emergency** | `POST /api/v1/sos-events` | `SOSEventCreateRequest` | `SOSEventResponse` (local audit record) |
| **Emergency** | `GET /api/v1/emergency-guidance`| None | `EmergencyGuidanceResponse` (112, 102, 14567) |
| **Analytics** | `GET /api/v1/analytics/overview` | Query (`period`: 7d/30d/90d) | `AnalyticsOverviewResponse` |
| **Analytics** | `GET /api/v1/analytics/export` | Query (`period`, `format`: json/csv) | `ExportResponse` / CSV stream |

---

## 5. Missing Functionality & Architecture Gaps

1. **Groq Provider Integration**:
   - `Backend/app/core/config.py` currently has empty `LLM_*` configuration fields.
   - Missing dedicated Groq client module utilizing OpenAI-compatible tool-calling specification (`tools`, `tool_choice`) with `openai/gpt-oss-120b` or configurable Groq model.
2. **Intent Classification & Entity Extraction Layer**:
   - The system needs an LLM-based intent classifier recognizing 25 distinct intents covering conversational language, typos, regional senior phrasing ("take my sugar medicine", "dr mehra visit", "swollen ankle").
   - Follow-up question engine for incomplete requests without guessing missing medical attributes.
3. **Dedicated Aura Endpoints**:
   - Missing canonical `POST /api/v1/aura/chat`.
   - Missing `POST /api/v1/aura/voice/transcribe` (multipart audio to Groq Whisper STT).
   - Missing `POST /api/v1/aura/voice/speak` (TTS audio generation via Piper/fallback).
   - Missing dedicated action confirmation routes `POST /api/v1/aura/actions/{id}/confirm` and `cancel`.
4. **App-Wide Navigation & Form Automation**:
   - Frontend lacks a unified navigation bridge that allows Aura to direct the user to specific screens (e.g. `/medications`, `/body-map`, `/reports`) or open specific modal forms with prefilled entity drafts.
5. **Cross-Screen Data Refresh Synchronization**:
   - When an action is confirmed through Aura (e.g. Dolo 650 added), active screens need immediate cache invalidation so updated records appear without manual page refresh.

---

## 6. Proposed Aura Tool Registry

The LLM is provided with 20 declarative tools across all Senior Sathi functional domains.

### 6.1 READ Operations (Immediate Execution After Auth)
1. `get_medications`: Retrieves active prescriptions, schedules, and remaining stock.
2. `get_medication_schedule`: Retrieves daily dose status for a specified date.
3. `get_body_map`: Retrieves anatomical regions and active symptoms.
4. `get_appointments`: Retrieves upcoming or past doctor consultations.
5. `get_medical_reports`: Retrieves uploaded diagnostic test reports.
6. `get_report_details`: Retrieves specific observations and reference ranges for a report.
7. `explain_medical_report`: Synthesizes clinical test results into plain elder-friendly explanations.
8. `get_checkin_history`: Retrieves past daily wellness check-ins.
9. `get_dashboard_summary`: Retrieves unified home overview data (vitals, doses, adherence).
10. `get_health_analytics`: Retrieves 7d/30d/90d trends (MAR, sleep, pain, mood).
11. `get_emergency_contacts`: Retrieves emergency contacts and hotlines.

### 6.2 WRITE Operations (Two-Phase User Confirmation Required)
12. `add_medication`: Proposes adding a new medication (validates against `MedicationCreateRequest`).
13. `update_medication`: Proposes updating medication details (dosage, schedule, instructions).
14. `delete_medication`: Proposes deleting a prescription.
15. `record_medication_dose`: Proposes recording a dose as taken, missed, or skipped.
16. `record_symptom`: Proposes logging a new symptom onto the Body Map (severity 0–10, site, pain type).
17. `update_symptom`: Proposes updating symptom progression or severity.
18. `delete_symptom`: Proposes resolving or removing a symptom.
19. `create_appointment`: Proposes scheduling a doctor consultation.
20. `update_appointment`: Proposes changing an appointment date/time.
21. `cancel_appointment`: Proposes cancelling a doctor appointment.
22. `submit_daily_checkin`: Proposes logging today's check-in (mood, sleep, energy, vitals, pain).
23. `add_emergency_contact`: Proposes adding a trusted caregiver contact.
24. `update_emergency_contact`: Proposes modifying contact details or primary status.
25. `initiate_emergency_sos`: Proposes triggering a local SOS event (strictly requires explicit user confirmation).

### 6.3 NAVIGATION & UI Operations
26. `navigate_to_screen`: Directs frontend to navigate to `/dashboard`, `/medications`, `/body-map`, `/reports`, `/appointments`, `/emergency`, `/settings`.
27. `open_module_form`: Instructs frontend to open a specific creation dialog (e.g. Add Medication modal) with prefilled entity fields.

---

## 7. Implementation Plan

```mermaid
flowchart TD
    UserMsg["User Input (Text or Voice)"] --> Safety["Safety Guard (Emergency & Injection Screening)"]
    Safety -->|Emergency Detected| EmergencyHotline["Deterministic Hotlines (112, 102, 14567)"]
    Safety -->|Normal| LLM["Groq LLM Client (openai/gpt-oss-120b)"]
    LLM --> IntentTool["Intent Classifier & Tool Selector"]
    IntentTool -->|Read Tool| ActionExec["Action Executor (Domain Services)"]
    ActionExec --> LLMResponse["Format Natural Clinical Response"]
    IntentTool -->|Write Tool| Validation["Pydantic Schema Validation"]
    Validation -->|Missing Info| FollowUp["Ask Follow-Up Question"]
    Validation -->|Complete Info| PendingAction["Create 15-Min PendingAction in DB"]
    PendingAction --> ActionPreview["Return Action Preview Card"]
    ActionPreview --> UserConfirm{"User Clicks Confirm?"}
    UserConfirm -->|Yes| ConfirmMgr["Execute via Service & Invalidate Frontend Cache"]
    UserConfirm -->|No| CancelMgr["Discard Action Proposal"]
```

### Steps:
1. **Groq Configuration & Settings**:
   - Update `Backend/app/core/config.py` with Groq LLM, STT, and TTS settings.
   - Update `Backend/.env.example` with clean template.
2. **Modular Agent Service Structure**:
   - Create `Backend/app/agents/aura/` modules: `agent.py`, `llm_client.py`, `intent_classifier.py`, `entity_extractor.py`, `conversation_manager.py`, `tool_registry.py`, `action_executor.py`, `confirmation_manager.py`, `safety_guard.py`, `prompts.py`.
   - Create `Backend/app/services/aura_service.py`.
3. **API Endpoints**:
   - Mount `/api/v1/aura/chat`, `/api/v1/aura/voice/transcribe`, `/api/v1/aura/voice/speak`, `/api/v1/aura/conversations/*`, `/api/v1/aura/actions/*`.
4. **Voice Integration**:
   - Implement Groq Whisper STT multipart transcription and Piper / TTS synthesis.
5. **Frontend Navigation Bridge**:
   - Implement `frontend/src/services/auraBridge.service.ts` for app-wide screen navigation, modal form opening, and automatic cache invalidation.
   - Update `frontend/src/store/auraStore.ts` and `AuraChatWindow.tsx` to handle navigation directives, voice recording upload, and TanStack query refreshes.
6. **Testing & Documentation**:
   - Automated Pytest test suite covering all 15 scenarios.
   - Generate `AURA_TOOL_REGISTRY.md`, `AURA_API_DOCUMENTATION.md`, and `AURA_TEST_REPORT.md`.

