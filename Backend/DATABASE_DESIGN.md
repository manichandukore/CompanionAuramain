# Senior Sathi – Database Architecture & Schema Specification

**Database Engine**: PostgreSQL 15+ (with SQLAlchemy 2.x Declarative Base & Alembic)  
**ORM Pattern**: SQLAlchemy 2.0 `Mapped`, `mapped_column`, strictly typed  
**Key Strategy**: Prefixed UUIDv4 strings (e.g. `usr_...`, `chk_...`, `sym_...`, `med_...`) for 1:1 parity with existing frontend models, or standard UUID strings with primary key indexing.  
**Multi-Tenancy**: Tenant-isolated per `user_id` on all clinical records.

---

## 1. Entity-Relationship Diagram (ERD)

```mermaid
erDiagram
    USERS ||--|| USER_PREFERENCES : "has preferences"
    USERS ||--o{ CAREGIVERS : "delegates to"
    USERS ||--o{ DOCTORS : "treated by"
    USERS ||--o{ HEALTH_CHECKINS : "logs daily"
    USERS ||--o{ SYMPTOMS : "reports"
    USERS ||--o{ MEDICATIONS : "prescribed"
    MEDICATIONS ||--o{ MEDICATION_DOSES : "schedules"
    USERS ||--o{ MEDICATION_DOSES : "tracks compliance"
    USERS ||--o{ MEDICAL_REPORTS : "uploads"
    MEDICAL_REPORTS ||--o{ EXTRACTED_LAB_VALUES : "extracts"
    USERS ||--o{ APPOINTMENTS : "books"
    USERS ||--o{ EMERGENCY_CONTACTS : "registers"
    USERS ||--o{ EMERGENCY_EVENTS : "triggers"
    USERS ||--o{ CHAT_CONVERSATIONS : "engages"
    CHAT_CONVERSATIONS ||--o{ CHAT_MESSAGES : "contains"

    USERS {
        string id PK
        string email UK
        string phone UK
        string hashed_password
        string name
        int age
        string gender
        string city
        string blood_group
        boolean is_active
        datetime created_at
        datetime updated_at
    }

    USER_PREFERENCES {
        string id PK
        string user_id FK,UK
        string font_size
        boolean high_contrast
        boolean voice_hints
        boolean sms_notifications
        boolean whatsapp_alerts
        boolean email_summary
        boolean caregiver_sync
    }

    HEALTH_CHECKINS {
        string id PK
        string user_id FK
        string checkin_date
        datetime timestamp
        string time_of_day
        string mood
        float sleep_hours
        string sleep_quality
        string energy_level
        int pain_score
        string pain_location
        int systolic_bp
        int diastolic_bp
        int blood_sugar
        string blood_sugar_type
        float weight_kg
        text symptom_notes
        boolean meds_taken_confirmed
        int water_glasses
        boolean is_draft
    }

    SYMPTOMS {
        string id PK
        string user_id FK
        string region_id
        string region_name
        string anatomical_side
        string symptom_name
        int pain_score
        string pain_type
        string onset_duration
        string frequency
        string status
        text aggravating_factors
        text relieving_factors
        text notes
        datetime logged_at
        datetime resolved_at
        string source
        boolean verified_by_patient
    }

    MEDICATIONS {
        string id PK
        string user_id FK
        string name
        string dosage
        string form
        string frequency
        string instructions
        string purpose
        string prescribed_by
        string start_date
        string end_date
        json scheduled_times
        int current_stock
        int refill_threshold
        string color_tag
        text notes
        boolean is_active
    }

    MEDICATION_DOSES {
        string id PK
        string user_id FK
        string medication_id FK
        string dosage
        string scheduled_time
        string scheduled_slot
        string instructions
        string status
        datetime taken_at
        string dose_date
    }

    MEDICAL_REPORTS {
        string id PK
        string user_id FK
        string title
        string category
        string report_date
        string lab_name
        string doctor_name
        string file_url
        string file_name
        string file_size
        string file_type
        string extraction_status
        text summary_note
        text ocr_raw_text
        datetime uploaded_at
    }

    EXTRACTED_LAB_VALUES {
        string id PK
        string report_id FK
        string metric_name
        string metric_value
        string unit
        string reference_range
        string status
        float confidence_score
    }

    APPOINTMENTS {
        string id PK
        string user_id FK
        string doctor_name
        string specialty
        string clinic_hospital
        datetime date_time
        string appointment_type
        string status
        string purpose
        boolean follow_up_reminder
        text notes
        json prescriptions_provided
    }

    EMERGENCY_CONTACTS {
        string id PK
        string user_id FK
        string name
        string relationship
        string phone
        string alt_phone
        boolean is_primary
        string address
        boolean can_receive_sos
        boolean whatsapp_enabled
    }

    EMERGENCY_EVENTS {
        string id PK
        string user_id FK
        datetime timestamp
        string triggered_by
        string status
        json notified_contacts
        text notes
    }

    CHAT_CONVERSATIONS {
        string id PK
        string user_id FK
        string title
        string last_message_snippet
        datetime created_at
        datetime updated_at
    }

    CHAT_MESSAGES {
        string id PK
        string conversation_id FK
        string sender
        text content
        string timestamp_label
        json structured_draft
        json attachments
        datetime created_at
    }
```

---

## 2. Detailed Table Specifications & Constraints

### 2.1 Table: `users`
Core identity table for registered senior citizens.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | `VARCHAR(64)` | PRIMARY KEY | Unique user identifier (`usr_...`) |
| `email` | `VARCHAR(255)` | UNIQUE, NOT NULL, INDEX | Primary login email |
| `phone` | `VARCHAR(32)` | UNIQUE, NOT NULL, INDEX | Senior phone number (supports login) |
| `hashed_password` | `VARCHAR(255)` | NOT NULL | Bcrypt / Argon2 hashed password |
| `name` | `VARCHAR(128)` | NOT NULL | Elder full name |
| `age` | `INTEGER` | NOT NULL, CHECK (`age >= 45`) | Senior age |
| `gender` | `VARCHAR(32)` | NOT NULL | Female, Male, Other |
| `city` | `VARCHAR(128)` | NOT NULL | City of residence |
| `blood_group` | `VARCHAR(16)` | NULLABLE | e.g. "B+", "O+", "A-" |
| `is_active` | `BOOLEAN` | DEFAULT TRUE, NOT NULL | Account state |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | DEFAULT `now()`, NOT NULL | Record creation |
| `updated_at` | `TIMESTAMP WITH TIME ZONE` | DEFAULT `now()`, NOT NULL | Record last update |

---

### 2.2 Table: `user_preferences`
Accessibility, typography scaling, and alert channel preferences.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | `VARCHAR(64)` | PRIMARY KEY | Preference record ID |
| `user_id` | `VARCHAR(64)` | FK -> `users.id` (ON DELETE CASCADE), UNIQUE | Owner senior |
| `font_size` | `VARCHAR(32)` | DEFAULT 'normal', CHECK IN ('normal', 'large', 'extra-large') | Elderly typography size |
| `high_contrast` | `BOOLEAN` | DEFAULT FALSE | High-contrast WCAG 2.1 AA mode |
| `voice_hints` | `BOOLEAN` | DEFAULT TRUE | Audio cue prompts |
| `sms_notifications` | `BOOLEAN` | DEFAULT TRUE | SMS dispatch |
| `whatsapp_alerts` | `BOOLEAN` | DEFAULT TRUE | WhatsApp broadcast |
| `email_summary` | `BOOLEAN` | DEFAULT TRUE | Weekly email clinical summary |
| `caregiver_sync` | `BOOLEAN` | DEFAULT TRUE | Real-time family sync flag |

---

### 2.3 Table: `caregivers`
Primary and secondary family caregivers linked to the senior.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | `VARCHAR(64)` | PRIMARY KEY | Caregiver ID |
| `user_id` | `VARCHAR(64)` | FK -> `users.id` (ON DELETE CASCADE), INDEX | Linked senior citizen |
| `name` | `VARCHAR(128)` | NOT NULL | Caregiver full name |
| `relationship` | `VARCHAR(64)` | NOT NULL | e.g. "Son", "Daughter", "Spouse" |
| `phone` | `VARCHAR(32)` | NOT NULL | Mobile number for notifications |
| `status` | `VARCHAR(32)` | DEFAULT 'active', CHECK IN ('active', 'pending') | Caregiver link status |
| `is_primary` | `BOOLEAN` | DEFAULT TRUE | Primary caregiver flag |

---

### 2.4 Table: `doctors`
Registered primary consulting doctors / geriatricians.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | `VARCHAR(64)` | PRIMARY KEY | Doctor record ID |
| `user_id` | `VARCHAR(64)` | FK -> `users.id` (ON DELETE CASCADE), INDEX | Linked patient |
| `name` | `VARCHAR(128)` | NOT NULL | e.g. "Dr. Example" |
| `specialty` | `VARCHAR(128)` | NOT NULL | e.g. "Senior Geriatrician & Cardiologist" |
| `clinic` | `VARCHAR(180)` | NOT NULL | e.g. "Example Clinic" |
| `phone` | `VARCHAR(32)` | NOT NULL | Clinic / Emergency phone |
| `is_primary` | `BOOLEAN` | DEFAULT TRUE | Primary care doctor flag |

---

### 2.5 Table: `health_checkins`
Daily wellness diary capturing vitals, subjective states, and sleep.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | `VARCHAR(64)` | PRIMARY KEY | Check-in record ID (`chk_...`) |
| `user_id` | `VARCHAR(64)` | FK -> `users.id` (ON DELETE CASCADE), INDEX | Owner senior |
| `checkin_date` | `VARCHAR(10)` | NOT NULL, INDEX | ISO date `YYYY-MM-DD` |
| `timestamp` | `TIMESTAMP WITH TIME ZONE` | DEFAULT `now()`, NOT NULL | Exact logging timestamp |
| `time_of_day` | `VARCHAR(16)` | CHECK IN ('morning', 'evening') | Morning / Evening check |
| `mood` | `VARCHAR(16)` | CHECK IN ('great', 'good', 'neutral', 'low') | Subjective mood |
| `sleep_hours` | `FLOAT` | CHECK (`sleep_hours >= 0 AND sleep_hours <= 24`) | Duration of sleep |
| `sleep_quality` | `VARCHAR(16)` | CHECK IN ('sound', 'restless', 'interrupted', 'insomnia') | Quality rating |
| `energy_level` | `VARCHAR(16)` | CHECK IN ('high', 'normal', 'low', 'exhausted') | Vitality score |
| `pain_score` | `INTEGER` | CHECK (`pain_score >= 0 AND pain_score <= 10`) | Pain visual analog scale 0-10 |
| `pain_location` | `VARCHAR(128)` | NULLABLE | Primary discomfort area |
| `systolic_bp` | `INTEGER` | NULLABLE, CHECK (`systolic_bp > 40 AND systolic_bp < 300`) | Systolic mmHg |
| `diastolic_bp` | `INTEGER` | NULLABLE, CHECK (`diastolic_bp > 30 AND diastolic_bp < 200`) | Diastolic mmHg |
| `blood_sugar` | `INTEGER` | NULLABLE, CHECK (`blood_sugar > 20 AND blood_sugar < 800`) | Blood glucose mg/dL |
| `blood_sugar_type` | `VARCHAR(24)` | NULLABLE, CHECK IN ('fasting', 'post-prandial', 'random') | Test state |
| `weight_kg` | `FLOAT` | NULLABLE, CHECK (`weight_kg > 20 AND weight_kg < 300`) | Body weight in kg |
| `symptom_notes` | `TEXT` | NULLABLE | Qualitative diary entry |
| `meds_taken_confirmed` | `BOOLEAN` | DEFAULT TRUE | Confirmed dose ingestion |
| `water_glasses` | `INTEGER` | DEFAULT 0, CHECK (`water_glasses >= 0`) | Hydration counter |
| `is_draft` | `BOOLEAN` | DEFAULT FALSE | Partial draft state |

*Index*: Composite UNIQUE on `(user_id, checkin_date, time_of_day)` to guarantee idempotent daily submissions.

---

### 2.6 Table: `symptoms`
Body map symptom entries, severity ratings, and clinical follow-up tracks.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | `VARCHAR(64)` | PRIMARY KEY | Symptom ID (`sym_...`) |
| `user_id` | `VARCHAR(64)` | FK -> `users.id` (ON DELETE CASCADE), INDEX | Owner senior |
| `region_id` | `VARCHAR(64)` | NOT NULL, INDEX | Anatomical region key (e.g. `knee-r`, `lumbar`) |
| `region_name` | `VARCHAR(128)` | NOT NULL | Human-readable region |
| `anatomical_side` | `VARCHAR(24)` | CHECK IN ('left', 'right', 'bilateral', 'midline') | Lateralization |
| `symptom_name` | `VARCHAR(160)` | NOT NULL | Clinical symptom description |
| `pain_score` | `INTEGER` | NOT NULL, CHECK (`pain_score >= 0 AND pain_score <= 10`) | Pain intensity 0-10 |
| `pain_type` | `VARCHAR(32)` | CHECK IN ('throbbing', 'sharp', 'dull-ache', 'burning', 'stiffness', 'tingling') | Quality of sensation |
| `onset_duration` | `VARCHAR(64)` | NOT NULL | e.g. "3 days", "2 weeks" |
| `frequency` | `VARCHAR(32)` | CHECK IN ('constant', 'intermittent', 'on-movement', 'morning-only') | Occurrence pattern |
| `status` | `VARCHAR(24)` | DEFAULT 'monitoring', CHECK IN ('monitoring', 'attention', 'resolved') | Clinical state |
| `aggravating_factors` | `TEXT` | NULLABLE | Exacerbating activities |
| `relieving_factors` | `TEXT` | NULLABLE | Interventions bringing relief |
| `notes` | `TEXT` | NULLABLE | Qualitative patient notes |
| `logged_at` | `TIMESTAMP WITH TIME ZONE` | DEFAULT `now()`, NOT NULL | First recorded date |
| `resolvedAt` | `TIMESTAMP WITH TIME ZONE` | NULLABLE | Date resolved |
| `source` | `VARCHAR(32)` | CHECK IN ('aura_chat', 'manual_entry', 'check_in') | Origin channel |
| `verified_by_patient` | `BOOLEAN` | DEFAULT TRUE | Elder confirmation |

---

### 2.7 Table: `medications`
Active prescriptions, inventory counts, and refill thresholds.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | `VARCHAR(64)` | PRIMARY KEY | Prescription ID (`med_...`) |
| `user_id` | `VARCHAR(64)` | FK -> `users.id` (ON DELETE CASCADE), INDEX | Owner senior |
| `name` | `VARCHAR(160)` | NOT NULL | Medicine trade name |
| `dosage` | `VARCHAR(64)` | NOT NULL | e.g. "40mg", "1 tablet" |
| `form` | `VARCHAR(24)` | CHECK IN ('tablet', 'capsule', 'syrup', 'injection', 'drops') | Galenic formulation |
| `frequency` | `VARCHAR(24)` | CHECK IN ('once_daily', 'twice_daily', 'thrice_daily', 'as_needed', 'custom') | Regimen frequency |
| `instructions` | `VARCHAR(24)` | CHECK IN ('before_meal', 'with_meal', 'after_meal', 'empty_stomach') | Ingestion guidance |
| `purpose` | `VARCHAR(180)` | NOT NULL | Indication (e.g. Hypertension) |
| `prescribed_by` | `VARCHAR(128)` | NOT NULL | Prescribing physician |
| `start_date` | `VARCHAR(10)` | NOT NULL | Regimen start date `YYYY-MM-DD` |
| `end_date` | `VARCHAR(10)` | NULLABLE | Regimen end date |
| `scheduled_times` | `JSONB / JSON` | NOT NULL | Array of time strings, e.g. `["09:00", "21:00"]` |
| `current_stock` | `INTEGER` | DEFAULT 0, CHECK (`current_stock >= 0`) | Available pill inventory |
| `refill_threshold` | `INTEGER` | DEFAULT 7, CHECK (`refill_threshold >= 0`) | Stock alert trigger count |
| `color_tag` | `VARCHAR(32)` | DEFAULT '#247C83' | Visual identifier tag |
| `notes` | `TEXT` | NULLABLE | Special handling notes |
| `is_active` | `BOOLEAN` | DEFAULT TRUE, NOT NULL | Active in schedule |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | DEFAULT `now()`, NOT NULL | Record creation |

---

### 2.8 Table: `medication_doses`
Daily dose occurrences with adherence timestamps.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | `VARCHAR(64)` | PRIMARY KEY | Dose event ID (`dose_...`) |
| `user_id` | `VARCHAR(64)` | FK -> `users.id` (ON DELETE CASCADE), INDEX | Owner senior |
| `medication_id` | `VARCHAR(64)` | FK -> `medications.id` (ON DELETE CASCADE), INDEX | Parent prescription |
| `dosage` | `VARCHAR(64)` | NOT NULL | Dosage string |
| `scheduled_time` | `VARCHAR(8)` | NOT NULL | e.g. "13:00" |
| `scheduled_slot` | `VARCHAR(24)` | CHECK IN ('morning', 'afternoon', 'evening', 'night') | Diurnal schedule slot |
| `instructions` | `VARCHAR(24)` | NOT NULL | Food timing instruction |
| `status` | `VARCHAR(16)` | DEFAULT 'pending', CHECK IN ('taken', 'missed', 'pending') | Adherence status |
| `taken_at` | `TIMESTAMP WITH TIME ZONE` | NULLABLE | Ingestion timestamp |
| `dose_date` | `VARCHAR(10)` | NOT NULL, INDEX | Target date `YYYY-MM-DD` |

*Index*: Composite index on `(user_id, dose_date, status)` for instantaneous today-timeline lookups.

---

### 2.9 Table: `medical_reports`
Document repository for diagnostic lab results and scans.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | `VARCHAR(64)` | PRIMARY KEY | Report ID (`rep_...`) |
| `user_id` | `VARCHAR(64)` | FK -> `users.id` (ON DELETE CASCADE), INDEX | Owner senior |
| `title` | `VARCHAR(180)` | NOT NULL | Report title |
| `category` | `VARCHAR(32)` | CHECK IN ('blood_test', 'imaging', 'prescription', 'discharge_summary', 'cardiac') | Clinical category |
| `report_date` | `VARCHAR(10)` | NOT NULL | Diagnostic date `YYYY-MM-DD` |
| `lab_name` | `VARCHAR(180)` | NULLABLE | Diagnostic facility |
| `doctor_name` | `VARCHAR(128)` | NULLABLE | Referring physician |
| `file_url` | `VARCHAR(255)` | NULLABLE | Static file access path |
| `file_name` | `VARCHAR(255)` | NOT NULL | Original filename |
| `file_size` | `VARCHAR(32)` | NOT NULL | Formatted string (e.g. "2.4 MB") |
| `file_type` | `VARCHAR(16)` | CHECK IN ('pdf', 'image') | MIME classification |
| `extraction_status` | `VARCHAR(32)` | CHECK IN ('processing', 'completed', 'manual_review_needed', 'failed') | OCR pipeline status |
| `summary_note` | `TEXT` | NOT NULL | AI-generated elder clinical summary |
| `ocr_raw_text` | `TEXT` | NULLABLE | Unstructured parsed text |
| `uploaded_at` | `TIMESTAMP WITH TIME ZONE` | DEFAULT `now()`, NOT NULL | Upload timestamp |

---

### 2.10 Table: `extracted_lab_values`
Granular structured biomarkers parsed from clinical reports.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | `VARCHAR(64)` | PRIMARY KEY | Biomarker ID (`val_...`) |
| `report_id` | `VARCHAR(64)` | FK -> `medical_reports.id` (ON DELETE CASCADE), INDEX | Parent diagnostic report |
| `metric_name` | `VARCHAR(128)` | NOT NULL | Test name (e.g. "HbA1c", "Total Cholesterol") |
| `metric_value` | `VARCHAR(64)` | NOT NULL | Numeric or qualitative value |
| `unit` | `VARCHAR(32)` | NOT NULL | Unit of measure (e.g. "mg/dL", "%") |
| `reference_range` | `VARCHAR(64)` | NOT NULL | Normal reference threshold |
| `status` | `VARCHAR(24)` | CHECK IN ('normal', 'high', 'low', 'critical') | Diagnostic flag |
| `confidence_score` | `FLOAT` | DEFAULT 1.0, CHECK (`confidence_score >= 0.0 AND confidence_score <= 1.0`) | OCR confidence |

---

### 2.11 Table: `appointments`
Outpatient consultations and geriatric follow-ups.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | `VARCHAR(64)` | PRIMARY KEY | Appointment ID (`apt_...`) |
| `user_id` | `VARCHAR(64)` | FK -> `users.id` (ON DELETE CASCADE), INDEX | Owner senior |
| `doctor_name` | `VARCHAR(128)` | NOT NULL | Clinician name |
| `specialty` | `VARCHAR(128)` | NOT NULL | Department / Specialty |
| `clinic_hospital` | `VARCHAR(180)` | NOT NULL | Venue / Hospital |
| `date_time` | `TIMESTAMP WITH TIME ZONE` | NOT NULL, INDEX | Appointment schedule |
| `appointment_type` | `VARCHAR(24)` | CHECK IN ('in_person', 'teleconsult', 'home_visit') | Consultation format |
| `status` | `VARCHAR(24)` | DEFAULT 'upcoming', CHECK IN ('upcoming', 'completed', 'cancelled') | Status lifecycle |
| `purpose` | `VARCHAR(255)` | NOT NULL | Reason for consultation |
| `follow_up_reminder` | `BOOLEAN` | DEFAULT TRUE | SMS/WhatsApp reminder enabled |
| `notes` | `TEXT` | NULLABLE | Preparation notes (e.g. fasting) |
| `prescriptions_provided` | `JSONB / JSON` | NULLABLE | Array of prescription names |

---

### 2.12 Table: `emergency_contacts`
Directory of priority emergency notification recipients.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | `VARCHAR(64)` | PRIMARY KEY | Contact ID (`em_c_...`) |
| `user_id` | `VARCHAR(64)` | FK -> `users.id` (ON DELETE CASCADE), INDEX | Owner senior |
| `name` | `VARCHAR(128)` | NOT NULL | Contact name |
| `relationship` | `VARCHAR(64)` | NOT NULL | Relationship to senior |
| `phone` | `VARCHAR(32)` | NOT NULL | Primary mobile number |
| `alt_phone` | `VARCHAR(32)` | NULLABLE | Secondary / landline number |
| `is_primary` | `BOOLEAN` | DEFAULT FALSE | Primary emergency contact |
| `address` | `VARCHAR(255)` | NULLABLE | Residential address |
| `can_receive_sos` | `BOOLEAN` | DEFAULT TRUE | Eligible for broadcast SOS alerts |
| `whatsapp_enabled` | `BOOLEAN` | DEFAULT TRUE | WhatsApp dispatch channel |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | DEFAULT `now()`, NOT NULL | Record creation |

---

### 2.13 Table: `emergency_events`
Audit trail of critical SOS triggers.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | `VARCHAR(64)` | PRIMARY KEY | Incident ID (`evt_sos_...`) |
| `user_id` | `VARCHAR(64)` | FK -> `users.id` (ON DELETE CASCADE), INDEX | Owner senior |
| `timestamp` | `TIMESTAMP WITH TIME ZONE` | DEFAULT `now()`, NOT NULL | Exact trigger time |
| `triggered_by` | `VARCHAR(128)` | NOT NULL | Patient or caregiver name |
| `status` | `VARCHAR(32)` | CHECK IN ('active', 'caregiver_acknowledged', 'resolved', 'test_call') | Incident state |
| `notified_contacts` | `JSONB / JSON` | NOT NULL | Array of notified contact names & phones |
| `notes` | `TEXT` | NULLABLE | Incident notes / resolution log |

---

### 2.14 Table: `chat_conversations`
Aura AI companion consultation threads.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | `VARCHAR(64)` | PRIMARY KEY | Conversation ID (`conv_...`) |
| `user_id` | `VARCHAR(64)` | FK -> `users.id` (ON DELETE CASCADE), INDEX | Owner senior |
| `title` | `VARCHAR(180)` | NOT NULL | Conversation topic / date label |
| `last_message_snippet` | `VARCHAR(255)` | NOT NULL | Preview string |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | DEFAULT `now()`, NOT NULL | Thread created |
| `updated_at` | `TIMESTAMP WITH TIME ZONE` | DEFAULT `now()`, NOT NULL, INDEX | Thread updated |

---

### 2.15 Table: `chat_messages`
Individual conversational turns with embedded clinical drafts.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | `VARCHAR(64)` | PRIMARY KEY | Message ID (`msg_...`) |
| `conversation_id` | `VARCHAR(64)` | FK -> `chat_conversations.id` (ON DELETE CASCADE), INDEX | Parent conversation |
| `sender` | `VARCHAR(16)` | CHECK IN ('user', 'aura', 'system') | Turn sender |
| `content` | `TEXT` | NOT NULL | Message body |
| `timestamp_label` | `VARCHAR(32)` | NOT NULL | Display time label (e.g. "11:15 AM") |
| `structured_draft` | `JSONB / JSON` | NULLABLE | Parsed clinical draft (`type`, `data`, `confirmed`, `status`) |
| `attachments` | `JSONB / JSON` | NULLABLE | Attached reports or images |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | DEFAULT `now()`, NOT NULL | Exact database timestamp |

---

## 3. Migration Strategy with Alembic

1. **Alembic Structure in `Backend/`**:
   ```
   Backend/
   ├── alembic/
   │   ├── env.py              # Configured with Base.metadata & dynamic DATABASE_URL
   │   ├── script.py.mako      # Template for clean migration scripts
   │   └── versions/           # Versioned migration scripts
   └── alembic.ini             # Alembic configuration
   ```
2. **Deterministic Version Sequencing**:
   - `001_initial_schema.py`: Tables `users`, `user_preferences`, `caregivers`, `doctors`.
   - `002_health_and_symptoms.py`: Tables `health_checkins`, `symptoms`.
   - `003_medications_and_doses.py`: Tables `medications`, `medication_doses`.
   - `004_reports_and_lab_values.py`: Tables `medical_reports`, `extracted_lab_values`.
   - `005_appointments_and_emergency.py`: Tables `appointments`, `emergency_contacts`, `emergency_events`.
   - `006_aura_chat.py`: Tables `chat_conversations`, `chat_messages`.
3. **Database Portability**:
   - Column types use portable SQLAlchemy definitions (`String`, `Integer`, `Float`, `Boolean`, `DateTime`, `Text`, `JSON`).
   - SQLite supports `JSON` via text-serialization, allowing smooth automated test runs in sandboxed environments without requiring a live external PostgreSQL process.

