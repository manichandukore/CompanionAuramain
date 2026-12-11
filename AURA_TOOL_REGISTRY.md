# Senior Sathi – Aura AI Tool Registry

## 1. Overview & Architecture

Aura acts as the centralized conversational intelligence layer for the Senior Sathi clinical wellness platform. Powered by the Groq LLM API (`openai/gpt-oss-120b` or configurable models) and OpenAI-compatible tool calling, Aura interfaces with all database models, services, and frontend screens.

### Tool Architecture Highlights
- **Declarative Function Definitions**: Strict JSON Schema specifications compliant with OpenAI / Groq tool calling formats.
- **Strict Two-Phase Confirmation**: Zero direct database writes by the LLM. All state-mutating operations (`WRITE` tools) generate an ephemeral `PendingAction` (15-minute TTL) requiring explicit patient review and confirmation.
- **Auditable Safety**: Read-only queries execute instantly; destructive operations require explicit user approval.
- **Senior-First UX**: Tool outputs are transformed into elder-friendly, respectful language (using "ji" and simple terminology) without medical jargon or fabricated metrics.

---

## 2. Tool Classification Matrix

| Tool Name | Tool Type | Mutation Target | User Confirmation Required | Underlying Service |
|:---|:---:|:---|:---:|:---|
| `get_active_medications` | **READ** | None | No | `MedicationService.list_medications` |
| `get_daily_doses` | **READ** | None | No | `MedicationService.list_doses_for_date` |
| `get_body_map_symptoms` | **READ** | None | No | `SymptomService.list_active_symptoms` |
| `get_symptom_history` | **READ** | None | No | `SymptomService.get_symptom_history` |
| `get_upcoming_appointments` | **READ** | None | No | `AppointmentService.list_appointments` |
| `get_health_reports` | **READ** | None | No | `ReportService.list_reports` |
| `get_checkin_summary` | **READ** | None | No | `CheckInService.get_checkin_history` |
| `get_dashboard_analytics` | **READ** | None | No | `AnalyticsService.get_overview` |
| `add_medication` | **WRITE** | `medications`, `schedules` | **Yes (Two-Phase)** | `MedicationService.create_medication` |
| `update_medication` | **WRITE** | `medications` | **Yes (Two-Phase)** | `MedicationService.update_medication` |
| `delete_medication` | **WRITE** | `medications` | **Yes (Two-Phase)** | `MedicationService.delete_medication` |
| `record_medication_dose` | **WRITE** | `medication_doses` | **Yes (Two-Phase)** | `MedicationService.update_dose_status` |
| `record_symptom` | **WRITE** | `symptoms`, `symptom_history` | **Yes (Two-Phase)** | `SymptomService.record_symptom` |
| `update_symptom` | **WRITE** | `symptoms`, `symptom_history` | **Yes (Two-Phase)** | `SymptomService.update_symptom` |
| `create_appointment` | **WRITE** | `appointments` | **Yes (Two-Phase)** | `AppointmentService.create_appointment` |
| `cancel_appointment` | **WRITE** | `appointments` | **Yes (Two-Phase)** | `AppointmentService.delete_appointment` |
| `submit_daily_checkin` | **WRITE** | `check_ins` | **Yes (Two-Phase)** | `CheckInService.save_checkin` |
| `add_emergency_contact` | **WRITE** | `emergency_contacts` | **Yes (Two-Phase)** | `EmergencyService.create_contact` |
| `initiate_emergency_sos` | **WRITE / ALERT** | `sos_events` | **Yes (Explicit Click)** | `EmergencyService.trigger_sos` |
| `navigate_to_screen` | **NAV** | UI Route State | No | `AuraBridgeService.navigateToScreen` |
| `open_module_form` | **NAV** | UI Modal State | No | `AuraBridgeService.openModuleForm` |

---

## 3. Detailed Tool Specifications

### 3.1 READ Tools

#### `get_active_medications`
- **Type**: `READ`
- **Purpose**: Retrieve the senior's active prescribed medications, dosages, food instructions, and stock levels.
- **Parameters**:
  - `include_stock` (*boolean*, optional, default: `true`): Whether to include current tablet stock and refill estimates.
- **Confirmation Required**: No.
- **Example Call**:
  ```json
  {"include_stock": true}
  ```
- **Example Response**:
  ```json
  {
    "count": 2,
    "medications": [
      {
        "id": "med_telm_01",
        "name": "Telmisartan 40mg",
        "dosage": "1 tablet (40mg)",
        "frequency": "once_daily",
        "instructions": "with_meal",
        "stock": 24,
        "refill_needed": false
      }
    ]
  }
  ```

#### `get_daily_doses`
- **Type**: `READ`
- **Purpose**: Retrieve scheduled doses for a specific date (defaults to today) with statuses (`taken`, `missed`, `scheduled`).
- **Parameters**:
  - `date_str` (*string*, optional): ISO date `YYYY-MM-DD`. Defaults to current date.
- **Confirmation Required**: No.
- **Example Call**:
  ```json
  {"date_str": "2026-03-01"}
  ```

#### `get_body_map_symptoms`
- **Type**: `READ`
- **Purpose**: Retrieve active physical discomfort records mapped to the 26 canonical anatomical body regions.
- **Parameters**:
  - `status` (*string*, optional): Filter by `"monitoring"`, `"attention"`, or `"resolved"`.
- **Confirmation Required**: No.
- **Example Call**:
  ```json
  {"status": "monitoring"}
  ```

#### `get_symptom_history`
- **Type**: `READ`
- **Purpose**: Retrieve progression logs for a specific symptom record.
- **Parameters**:
  - `symptom_id` (*string*, required): Unique ID of the symptom.
- **Confirmation Required**: No.

#### `get_upcoming_appointments`
- **Type**: `READ`
- **Purpose**: Query doctor visits and hospital consultations scheduled for the elder.
- **Parameters**:
  - `days_ahead` (*integer*, optional, default: `30`): Lookahead window in days.
- **Confirmation Required**: No.

#### `get_health_reports`
- **Type**: `READ`
- **Purpose**: Query uploaded lab reports, diagnostic panels, and blood test findings.
- **Parameters**:
  - `limit` (*integer*, optional, default: `5`): Maximum number of recent reports to inspect.
- **Confirmation Required**: No.

#### `get_checkin_summary`
- **Type**: `READ`
- **Purpose**: Fetch recent daily wellness check-ins (sleep hours, mood ratings, energy levels, and pain).
- **Parameters**:
  - `days` (*integer*, optional, default: `7`): Number of past days.
- **Confirmation Required**: No.

#### `get_dashboard_analytics`
- **Type**: `READ`
- **Purpose**: Fetch aggregated wellness summary across all modules for charts and quick cards.
- **Parameters**:
  - `timeframe` (*string*, optional, default: `"30d"`): `"7d"`, `"30d"`, or `"90d"`.
- **Confirmation Required**: No.

---

### 3.2 WRITE Tools (Two-Phase Confirmation Protected)

#### `add_medication`
- **Type**: `WRITE`
- **Purpose**: Propose adding a new prescribed medicine to the elder's daily schedule.
- **Parameters**:
  - `name` (*string*, required): Medicine name and strength (e.g., `"Metformin 500mg"`).
  - `dosage` (*string*, required): Prescribed dose quantity (e.g., `"500mg"`, `"1 tablet"`).
  - `frequency` (*string*, required): `"once_daily"`, `"twice_daily"`, `"thrice_daily"`, `"as_needed"`.
  - `scheduled_times` (*array of strings*, optional): Daily times in 24-hr `HH:MM` format (e.g., `["08:00", "20:00"]`).
  - `instructions` (*string*, optional): `"before_meal"`, `"with_meal"`, `"after_meal"`, `"empty_stomach"`.
  - `purpose` (*string*, optional): Treated clinical indication.
  - `prescribed_by` (*string*, optional): Physician or clinic name.
  - `current_stock` (*integer*, optional): Initial pack tablet count (default: `30`).
  - `refill_threshold` (*integer*, optional): Low-stock alert threshold (default: `7`).
- **Confirmation Flow**: Creates `PendingAction` (type: `"medication"`, TTL: 15 mins). On user click `Confirm & Save`, invokes `MedicationService.create_medication`, creates recurrence schedules, and initializes doses.
- **Example Call**:
  ```json
  {
    "name": "Metformin 500mg",
    "dosage": "500mg",
    "frequency": "twice_daily",
    "scheduled_times": ["08:00", "20:00"],
    "instructions": "with_meal",
    "purpose": "Blood sugar regulation",
    "prescribed_by": "Dr. Example"
  }
  ```

#### `record_medication_dose`
- **Type**: `WRITE`
- **Purpose**: Propose logging a scheduled dose occurrence as taken, missed, or skipped.
- **Parameters**:
  - `dose_id` (*string*, required): Unique ID of the scheduled dose.
  - `status` (*string*, required): `"taken"`, `"missed"`, `"skipped"`.
  - `medication_name` (*string*, optional): Medicine name for user-friendly preview card.
- **Confirmation Flow**: Creates `PendingAction` (type: `"dose"`). On user confirmation, commits status update and decrements stock if taken.

#### `record_symptom`
- **Type**: `WRITE`
- **Purpose**: Propose recording a physical symptom onto the elder's anatomical Body Map.
- **Parameters**:
  - `body_region_id` (*string*, required): Canonical anatomical region code (e.g., `"knee-r"`, `"knee-l"`, `"lumbar"`, `"neck"`, `"shoulder-r"`, `"head"`).
  - `symptom_name` (*string*, required): Descriptive title (e.g., `"Right Knee Ache"`).
  - `severity` (*integer*, required): Self-reported severity score from `0` (none) to `10` (worst).
  - `pain_type` (*string*, optional): `"throbbing"`, `"sharp"`, `"dull-ache"`, `"burning"`, `"stiffness"`, `"tingling"`.
  - `onset_duration` (*string*, optional): Duration pattern (e.g., `"3 days"`).
  - `notes` (*string*, optional): Contextual observations.
- **Confirmation Flow**: Creates `PendingAction` (type: `"symptom"`). On confirmation, records symptom in database with `source="aura_chat"`.

#### `create_appointment`
- **Type**: `WRITE`
- **Purpose**: Propose booking an upcoming doctor or clinic consultation.
- **Parameters**:
  - `doctor_name` (*string*, required): Doctor's full name.
  - `specialty` (*string*, optional): Medical discipline.
  - `clinic_hospital` (*string*, optional): Facility name and address.
  - `date_time` (*string*, required): ISO 8601 appointment datetime.
  - `type` (*string*, optional): `"in_person"` or `"video"`.
  - `purpose` (*string*, optional): Reason for consultation.
- **Confirmation Flow**: Creates `PendingAction` (type: `"appointment"`). On confirmation, commits to `appointments` table and sets automated reminders.

#### `cancel_appointment`
- **Type**: `WRITE`
- **Purpose**: Propose cancelling an existing doctor appointment.
- **Parameters**:
  - `appointment_id` (*string*, required): ID of appointment to cancel.
  - `doctor_name` (*string*, optional): Name of doctor for preview card.
- **Confirmation Flow**: Creates `PendingAction` with cancellation directive. On confirmation, safely removes the visit from schedule.

#### `submit_daily_checkin`
- **Type**: `WRITE`
- **Purpose**: Propose submitting daily wellness check-in (mood, sleep, energy, vitals).
- **Parameters**:
  - `mood` (*string*, required): `"happy"`, `"good"`, `"calm"`, `"anxious"`, `"low"`.
  - `sleep_hours` (*number*, required): Self-reported sleep duration in hours.
  - `energy_level` (*integer*, required): Energy score from `1` to `10`.
  - `pain_score` (*integer*, optional): General body pain score from `0` to `10`.
- **Confirmation Flow**: Creates `PendingAction` (type: `"check_in"`). On confirmation, commits check-in and updates dashboard streak.

#### `add_emergency_contact`
- **Type**: `WRITE`
- **Purpose**: Propose adding a primary caregiver or doctor emergency contact.
- **Parameters**:
  - `name` (*string*, required): Full name.
  - `relationship` (*string*, required): Relationship (e.g., `"Son"`, `"Daughter"`, `"Physician"`).
  - `phone` (*string*, required): Valid telephone number with country code.
  - `is_primary` (*boolean*, optional, default: `false`): Designate as primary responder.
- **Confirmation Flow**: Creates `PendingAction` (type: `"emergency_contact"`).

---

### 3.3 NAVIGATION & UI DIRECTIVE Tools

#### `navigate_to_screen`
- **Type**: `NAV`
- **Purpose**: Programmatically steer the frontend router to any authenticated screen.
- **Parameters**:
  - `screen` (*string*, required): Route path: `"/dashboard"`, `"/body-map"`, `"/medications"`, `"/appointments"`, `"/reports"`, `"/check-in"`, `"/emergency"`, `"/settings"`.
  - `reason` (*string*, optional): Elder-friendly explanation.
- **Execution**: Emitted as a structured attachment in `auraMsg.attachments`. Processed immediately on client by `AuraBridgeService.navigateToScreen(screen)` without reload.

#### `open_module_form`
- **Type**: `NAV`
- **Purpose**: Trigger an in-page modal dialog for elder data entry.
- **Parameters**:
  - `module` (*string*, required): `"medication"`, `"symptom"`, `"appointment"`, `"checkin"`, `"emergency_contact"`.
  - `prefill_data` (*object*, optional): Key-value pairs to prefill form fields.
- **Execution**: Emitted in `auraMsg.attachments`. Processed on client by `AuraBridgeService.openModuleForm(module, prefill_data)`.

