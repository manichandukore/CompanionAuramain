# Senior Sathi – Backend API Mapping & Contract Specification

**Target Package**: ₹8,500 Advanced Standard Package  
**Architecture**: Python 3.11+, FastAPI, PostgreSQL, SQLAlchemy 2.x, Pydantic v2  
**Client**: React 18 + TypeScript + Tailwind CSS + Vite  
**Integration Base URL**: `http://localhost:8000/api/v1`  
**Authentication Scheme**: HTTP Bearer JWT (`Authorization: Bearer <token>`)

---

## 1. Architectural Principles & Optimization Strategy

1. **Shared Resource Reuse Over Endpoint Duplication**:
   - The **Smart Health Dashboard** (`/dashboard`) does not query a monolithic `/dashboard` endpoint. Instead, it concurrently leverages domain-specific endpoints (`/health/check-ins`, `/medications/doses/today`, `/health/symptoms`, `/appointments`, and `/health/analytics?period=7d`). This reuses cached query plans and avoids redundant API surface.
   - The **Aura AI Clinical Companion** (`/aura`) writes structured clinical insights directly into domain models via `/aura/messages/{id}/confirm-draft`, transforming clinical drafts into validated records in the `symptoms` table rather than keeping siloed chatbot state.
   - The **Health Analytics** module (`/analytics`) aggregates data directly from `health_checkins`, `medication_doses`, and `symptoms` via a unified `/health/analytics` endpoint parameterized by query string (`period=7d|30d|90d`).
2. **Strict Contract Alignment**:
   - Requests and responses serialize to **camelCase** via Pydantic v2 `alias_generator = to_camel` and `populate_by_name = True`, ensuring 100% type-compatibility with TypeScript models in `frontend/src/types/index.ts`.
3. **Graceful Degraded States**:
   - If optional vitals (e.g., blood sugar, blood pressure) are omitted in daily check-ins, schemas validate `None` and maintain database nullability without 422 errors.

---

## 2. Comprehensive API Catalog by Module

```
Summary Matrix:
├── Authentication & Access Control (5 endpoints)
├── User Profile & Accessibility Settings (3 endpoints)
├── Daily Health Check-Ins & Vitals (2 endpoints)
├── Interactive Body Map & Symptom Management (5 endpoints)
├── Longitudinal Health Analytics (1 endpoint)
├── Medication Schedule & Dose Compliance (6 endpoints)
├── Aura Clinical AI Companion (4 endpoints)
├── Medical Reports & OCR Extraction (4 endpoints)
├── Clinical Appointments & Consultations (4 endpoints)
└── Emergency Contacts & SOS Dispatch Network (5 endpoints)
Total: 35 Reusable, Validated REST APIs
```

---

### Module 0: Authentication & Identity Management

#### 0.1 User Registration
- **Method & Path**: `POST /api/v1/auth/register`
- **Auth Required**: No (Public)
- **Owning Tables**: `users`, `caregivers`, `user_preferences`
- **Frontend Integration**: `frontend/src/services/auth.service.ts` -> `authService.register()` (called from `frontend/src/pages/auth/LoginPage.tsx`)
- **Request Schema (`RegisterPayload`)**:
  ```json
  {
    "name": "Demo User",
    "email": "senior@example.com",
    "phone": "+91 00000 00000",
    "age": 68,
    "gender": "Female",
    "city": "New Delhi",
    "password": "Demo-Only-Change-Me!",
    "caregiverName": "Caregiver Example",
    "caregiverPhone": "+91 00000 00001"
  }
  ```
- **Response Schema (`AuthResponse`, Status `201 Created`)**:
  ```json
  {
    "user": {
      "id": "usr_9b1deb4d3b7d",
      "name": "Demo User",
      "email": "senior@example.com",
      "phone": "+91 00000 00000",
      "age": 68,
      "gender": "Female",
      "city": "New Delhi",
      "bloodGroup": "B+",
      "primaryCaregiver": {
        "name": "Caregiver Example",
        "relationship": "Family Member",
        "phone": "+91 00000 00001",
        "status": "active"
      },
      "primaryDoctor": {
        "name": "Dr. Example",
        "specialty": "Senior Geriatrician & Cardiologist",
        "clinic": "Example Clinic",
        "phone": "+91 00000 00003"
      },
      "preferences": {
        "fontSize": "normal",
        "highContrast": false,
        "voiceHints": true,
        "smsNotifications": true,
        "whatsappAlerts": true,
        "emailSummary": true,
        "caregiverSync": true
      }
    },
    "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
  }
  ```

#### 0.2 User Login
- **Method & Path**: `POST /api/v1/auth/login`
- **Auth Required**: No (Public)
- **Owning Tables**: `users`
- **Frontend Integration**: `authService.login()` in `LoginPage.tsx`
- **Request Schema (`LoginCredentials`)**:
  ```json
  {
    "identifier": "senior@example.com",
    "password": "Demo-Only-Change-Me!",
    "rememberMe": true
  }
  ```
  *Note: `identifier` can be either an email address or mobile phone number.*
- **Response Schema (`AuthResponse`, Status `200 OK`)**: Same as 0.1.

#### 0.3 Password Reset Request
- **Method & Path**: `POST /api/v1/auth/forgot-password`
- **Auth Required**: No (Public)
- **Owning Tables**: `users`, `password_reset_tokens`
- **Frontend Integration**: `authService.requestPasswordReset()` in `LoginPage.tsx`
- **Request Schema**:
  ```json
  {
    "identifier": "senior@example.com"
  }
  ```
- **Response Schema (Status `200 OK`)**:
  ```json
  {
    "success": true,
    "message": "A secure verification code has been dispatched to senior@example.com."
  }
  ```

#### 0.4 Current User Session Verification
- **Method & Path**: `GET /api/v1/auth/me`
- **Auth Required**: Yes (Bearer JWT)
- **Owning Tables**: `users`, `caregivers`, `doctors`, `user_preferences`
- **Frontend Integration**: `authService.getCurrentUser()` (invoked on app launch)
- **Response Schema (`User`, Status `200 OK`)**: Serialized `User` object matching TypeScript interface.

#### 0.5 Logout
- **Method & Path**: `POST /api/v1/auth/logout`
- **Auth Required**: Yes (Bearer JWT)
- **Owning Tables**: `revoked_tokens` / session cache
- **Frontend Integration**: `authService.logout()` in `Topbar.tsx` & `SettingsPage.tsx`
- **Response Schema (Status `200 OK`)**:
  ```json
  {
    "success": true,
    "message": "Session terminated successfully."
  }
  ```

---

### Module 1: Profile & Preferences Management (Settings)

#### 1.1 Update User Profile & Accessibility Preferences
- **Method & Path**: `PUT /api/v1/users/profile`
- **Auth Required**: Yes (Bearer JWT)
- **Owning Tables**: `users`, `user_preferences`
- **Frontend Integration**: `frontend/src/pages/settings/SettingsPage.tsx` -> `handleSaveProfile`
- **Request Schema (`UpdateProfilePayload`)**:
  ```json
  {
    "name": "Demo User",
    "phone": "+91 00000 00000",
    "city": "New Delhi",
    "bloodGroup": "B+",
    "email": "senior@example.com",
    "preferences": {
      "fontSize": "normal",
      "highContrast": false,
      "voiceHints": true,
      "smsNotifications": true,
      "whatsappAlerts": true,
      "emailSummary": true,
      "caregiverSync": true
    }
  }
  ```
- **Response Schema (`User`, Status `200 OK`)**: Updated `User` object.

#### 1.2 Change Password
- **Method & Path**: `POST /api/v1/users/change-password`
- **Auth Required**: Yes (Bearer JWT)
- **Owning Tables**: `users`
- **Frontend Integration**: `SettingsPage.tsx` -> `handleChangePassword`
- **Request Schema**:
  ```json
  {
    "oldPassword": "Demo-Only-Change-Me!",
    "newPassword": "NewSecurePassword2026#"
  }
  ```
- **Response Schema (Status `200 OK`)**:
  ```json
  {
    "success": true,
    "message": "Portal access credentials updated successfully."
  }
  ```

#### 1.3 Reset Demo Data
- **Method & Path**: `POST /api/v1/dev/reset-demo`
- **Auth Required**: Yes (Bearer JWT)
- **Owning Tables**: All tables for the authenticated user
- **Frontend Integration**: `SettingsPage.tsx` -> `handleResetData`
- **Response Schema (Status `200 OK`)**:
  ```json
  {
    "success": true,
    "message": "All clinical records reset to initial Demo User baseline."
  }
  ```

---

### Module 2: Smart Health Dashboard

> **Optimization Notice**: The Smart Health Dashboard aggregates domain services. No dedicated monolithic `/dashboard` endpoint is created.
> The dashboard UI concurrently executes:
> 1. `GET /api/v1/health/check-ins`
> 2. `GET /api/v1/medications/doses/today`
> 3. `GET /api/v1/health/symptoms`
> 4. `GET /api/v1/appointments`
> 5. `GET /api/v1/health/analytics?period=7d`
> 
> When the senior clicks **"Take Now"** on the dashboard medicine card, it calls:
> `POST /api/v1/medications/doses/{id}/status` with `{"status": "taken"}`.

---

### Module 3: Daily Health Check-In & Vitals Logging

#### 3.1 List Health Check-Ins
- **Method & Path**: `GET /api/v1/health/check-ins`
- **Auth Required**: Yes (Bearer JWT)
- **Owning Tables**: `health_checkins`
- **Frontend Integration**: `healthService.getCheckIns()` (used in `CheckInPage.tsx`, `DashboardPage.tsx`)
- **Query Parameters**: `limit` (default: 30), `offset` (default: 0)
- **Response Schema (`List[HealthCheckIn]`, Status `200 OK`)**:
  ```json
  [
    {
      "id": "chk_20261104_01",
      "date": "2026-11-04",
      "timestamp": "2026-11-04T08:30:00Z",
      "timeOfDay": "morning",
      "mood": "good",
      "sleepHours": 7.0,
      "sleepQuality": "sound",
      "energyLevel": "normal",
      "painScore": 3,
      "painLocation": "Right Knee",
      "systolicBP": 128,
      "diastolicBP": 82,
      "bloodSugar": 118,
      "bloodSugarType": "fasting",
      "weightKg": 64.5,
      "symptomNotes": "Feeling energetic after morning breakfast; mild right knee stiffness on stairs.",
      "medsTakenConfirmed": true,
      "waterGlasses": 6,
      "isDraft": false
    }
  ]
  ```

#### 3.2 Save Daily Check-In
- **Method & Path**: `POST /api/v1/health/check-ins`
- **Auth Required**: Yes (Bearer JWT)
- **Owning Tables**: `health_checkins`
- **Frontend Integration**: `healthService.saveCheckIn()` in `CheckInPage.tsx`
- **Request Schema (`HealthCheckInCreate`)**:
  ```json
  {
    "date": "2026-11-04",
    "timeOfDay": "morning",
    "mood": "good",
    "sleepHours": 7.0,
    "sleepQuality": "sound",
    "energyLevel": "normal",
    "painScore": 3,
    "painLocation": "Right Knee",
    "systolicBP": 128,
    "diastolicBP": 82,
    "bloodSugar": 118,
    "bloodSugarType": "fasting",
    "weightKg": 64.5,
    "symptomNotes": "Feeling energetic after morning breakfast.",
    "medsTakenConfirmed": true,
    "waterGlasses": 6
  }
  ```
- **Response Schema (`HealthCheckIn`, Status `201 Created` or `200 OK` on update)**: Idempotent by `(user_id, date, time_of_day)`.

---

### Module 4: Interactive Body Map & Symptom Management

#### 4.1 List Symptoms
- **Method & Path**: `GET /api/v1/health/symptoms`
- **Auth Required**: Yes (Bearer JWT)
- **Owning Tables**: `symptoms`
- **Frontend Integration**: `healthService.getSymptoms()` (used in `BodyMapPage.tsx`, `DashboardPage.tsx`)
- **Query Parameters**: `status` (`monitoring` | `attention` | `resolved`), `regionId`
- **Response Schema (`List[Symptom]`, Status `200 OK`)**:
  ```json
  [
    {
      "id": "sym_knee_r_01",
      "regionId": "knee-r",
      "regionName": "Right Knee",
      "anatomicalSide": "right",
      "symptomName": "Right Knee Joint Pain",
      "painScore": 6,
      "painType": "dull-ache",
      "onsetDuration": "3 days (since Oct 21)",
      "frequency": "on-movement",
      "status": "monitoring",
      "aggravatingFactors": "Stair climbing, morning movement",
      "relievingFactors": "Warm compress application, rest",
      "notes": "Reported pain on medial compartment when ascending stairs.",
      "loggedAt": "2026-11-01T10:00:00Z",
      "resolvedAt": null,
      "source": "aura_chat",
      "verifiedByPatient": true
    }
  ]
  ```

#### 4.2 Add Symptom
- **Method & Path**: `POST /api/v1/health/symptoms`
- **Auth Required**: Yes (Bearer JWT)
- **Owning Tables**: `symptoms`
- **Frontend Integration**: `healthService.addSymptom()` in `BodyMapPage.tsx`
- **Request Schema (`SymptomCreate`)**:
  ```json
  {
    "regionId": "knee-r",
    "regionName": "Right Knee",
    "anatomicalSide": "right",
    "symptomName": "Right Knee Discomfort",
    "painScore": 6,
    "painType": "dull-ache",
    "onsetDuration": "3 days",
    "frequency": "on-movement",
    "status": "monitoring",
    "aggravatingFactors": "Stair climbing",
    "relievingFactors": "Warm compress",
    "notes": "Pain exacerbated when descending stairs",
    "source": "manual_entry",
    "verifiedByPatient": true
  }
  ```
- **Response Schema (`Symptom`, Status `201 Created`)**

#### 4.3 Update Symptom
- **Method & Path**: `PATCH /api/v1/health/symptoms/{id}`
- **Auth Required**: Yes (Bearer JWT)
- **Owning Tables**: `symptoms`
- **Frontend Integration**: `healthService.updateSymptom()` in `BodyMapPage.tsx`
- **Request Schema (`SymptomUpdate`)**: Partial fields of `SymptomCreate`.
- **Response Schema (`Symptom`, Status `200 OK`)**

#### 4.4 Resolve Symptom
- **Method & Path**: `POST /api/v1/health/symptoms/{id}/resolve`
- **Auth Required**: Yes (Bearer JWT)
- **Owning Tables**: `symptoms`
- **Frontend Integration**: `healthService.resolveSymptom()` in `BodyMapPage.tsx`
- **Response Schema (`Symptom`, Status `200 OK`)**: Sets `status="resolved"` and `resolvedAt=now()`.

#### 4.5 Delete Symptom
- **Method & Path**: `DELETE /api/v1/health/symptoms/{id}`
- **Auth Required**: Yes (Bearer JWT)
- **Owning Tables**: `symptoms`
- **Frontend Integration**: `healthService.deleteSymptom()` in `BodyMapPage.tsx`
- **Response Schema (Status `204 No Content`)**

---

### Module 5: Health Analytics & Clinical Trends

#### 5.1 Get Longitudinal Wellness Summary
- **Method & Path**: `GET /api/v1/health/analytics`
- **Auth Required**: Yes (Bearer JWT)
- **Owning Tables**: `health_checkins`, `medication_doses`, `symptoms`
- **Frontend Integration**: `healthService.getWellnessSummary(period)` (in `AnalyticsPage.tsx`, `DashboardPage.tsx`)
- **Query Parameters**: `period` (`7d` | `30d` | `90d`, default: `7d`)
- **Response Schema (`WellnessSummary`, Status `200 OK`)**:
  ```json
  {
    "period": "7d",
    "adherencePercentage": 96,
    "totalDosesScheduled": 28,
    "totalDosesTaken": 27,
    "checkInCompletionRate": 100,
    "averageSleepHours": 7.1,
    "averagePainScore": 2.8,
    "topReportedSymptoms": [
      { "symptom": "Right Knee Joint Pain", "count": 5 },
      { "symptom": "Lower Back Stiffness", "count": 3 }
    ],
    "clinicalObservations": [
      "Medication adherence remains exceptional at 96% over the rolling 7-day period.",
      "Blood pressure measurements (systolic avg 128 mmHg) remain well-controlled under Telmisartan therapy.",
      "Right knee pain demonstrates correlation with high morning mobility. Recommended warm therapy routine active."
    ]
  }
  ```

---

### Module 6: Medication Management & Dose Scheduling

#### 6.1 List Prescribed Medications
- **Method & Path**: `GET /api/v1/medications`
- **Auth Required**: Yes (Bearer JWT)
- **Owning Tables**: `medications`
- **Frontend Integration**: `medicationService.getMedications()` in `MedicationsPage.tsx`
- **Response Schema (`List[Medication]`, Status `200 OK`)**:
  ```json
  [
    {
      "id": "med_telmisartan_01",
      "name": "Telmisartan 40mg",
      "dosage": "1 tablet (40mg)",
      "form": "tablet",
      "frequency": "once_daily",
      "instructions": "with_meal",
      "purpose": "Blood pressure control",
      "prescribedBy": "Dr. Example",
      "startDate": "2024-01-15",
      "endDate": null,
      "scheduledTimes": ["13:00"],
      "currentStock": 24,
      "refillThreshold": 7,
      "colorTag": "#247C83",
      "notes": "Take consistently with afternoon lunch"
    }
  ]
  ```

#### 6.2 Add Prescribed Medication
- **Method & Path**: `POST /api/v1/medications`
- **Auth Required**: Yes (Bearer JWT)
- **Owning Tables**: `medications`, `medication_doses`
- **Frontend Integration**: `medicationService.addMedication()` in `MedicationsPage.tsx`
- **Request Schema (`MedicationCreate`)**:
  ```json
  {
    "name": "Metformin 500mg",
    "dosage": "1 tablet",
    "form": "tablet",
    "frequency": "twice_daily",
    "instructions": "after_meal",
    "purpose": "Type 2 Diabetes Glycemic Control",
    "prescribedBy": "Dr. Example",
    "startDate": "2026-11-04",
    "scheduledTimes": ["08:30", "20:30"],
    "currentStock": 60,
    "refillThreshold": 10,
    "notes": "Take after breakfast and dinner"
  }
  ```
- **Response Schema (`Medication`, Status `201 Created`)**

#### 6.3 Update Medication
- **Method & Path**: `PATCH /api/v1/medications/{id}`
- **Auth Required**: Yes (Bearer JWT)
- **Owning Tables**: `medications`
- **Frontend Integration**: `medicationService.updateMedication()` in `MedicationsPage.tsx`
- **Request Schema (`MedicationUpdate`)**: Partial fields of `MedicationCreate`.
- **Response Schema (`Medication`, Status `200 OK`)**

#### 6.4 Delete Medication
- **Method & Path**: `DELETE /api/v1/medications/{id}`
- **Auth Required**: Yes (Bearer JWT)
- **Owning Tables**: `medications`, `medication_doses`
- **Frontend Integration**: `medicationService.deleteMedication()` in `MedicationsPage.tsx`
- **Response Schema (Status `204 No Content`)**

#### 6.5 Get Today's Doses
- **Method & Path**: `GET /api/v1/medications/doses/today`
- **Auth Required**: Yes (Bearer JWT)
- **Owning Tables**: `medication_doses`, `medications`
- **Frontend Integration**: `medicationService.getTodayDoses()` (used in `MedicationsPage.tsx`, `DashboardPage.tsx`, `AuraPage.tsx`)
- **Response Schema (`List[MedicationDose]`, Status `200 OK`)**:
  ```json
  [
    {
      "id": "dose_20261104_01",
      "medicationId": "med_telmisartan_01",
      "medicationName": "Telmisartan 40mg",
      "dosage": "1 tablet (40mg)",
      "scheduledTime": "13:00",
      "scheduledSlot": "afternoon",
      "instructions": "with_meal",
      "status": "taken",
      "takenAt": "2026-11-04T13:12:00Z",
      "date": "2026-11-04"
    }
  ]
  ```

#### 6.6 Update Dose Status (Taken / Missed / Pending)
- **Method & Path**: `POST /api/v1/medications/doses/{id}/status`
- **Auth Required**: Yes (Bearer JWT)
- **Owning Tables**: `medication_doses`, `medications` (decrements `currentStock` when marked `taken`)
- **Frontend Integration**: `medicationService.markDoseStatus()` in `DashboardPage.tsx` & `MedicationsPage.tsx`
- **Request Schema**:
  ```json
  {
    "status": "taken"
  }
  ```
- **Response Schema (`MedicationDose`, Status `200 OK`)**

---

### Module 7: Aura AI Clinical Companion

#### 7.1 List Conversations
- **Method & Path**: `GET /api/v1/aura/conversations`
- **Auth Required**: Yes (Bearer JWT)
- **Owning Tables**: `chat_conversations`
- **Frontend Integration**: `auraService.getConversations()` in `AuraPage.tsx`
- **Response Schema (`List[ChatConversation]`, Status `200 OK`)**:
  ```json
  [
    {
      "id": "conv_today",
      "title": "Today's Clinical Check-In",
      "lastMessageSnippet": "I understand you are experiencing discomfort with your knee...",
      "updatedAt": "2026-11-04T11:20:00Z",
      "createdAt": "2026-11-04T08:00:00Z"
    }
  ]
  ```

#### 7.2 Get Messages for Conversation
- **Method & Path**: `GET /api/v1/aura/conversations/{id}/messages`
- **Auth Required**: Yes (Bearer JWT)
- **Owning Tables**: `chat_messages`
- **Frontend Integration**: `auraService.getMessages(conversationId)` in `AuraPage.tsx`
- **Response Schema (`List[ChatMessage]`, Status `200 OK`)**:
  ```json
  [
    {
      "id": "msg_u_01",
      "conversationId": "conv_today",
      "sender": "user",
      "content": "My right knee is feeling stiff again when taking stairs.",
      "timestamp": "11:15 AM",
      "structuredDraft": null,
      "attachments": []
    },
    {
      "id": "msg_a_02",
      "conversationId": "conv_today",
      "sender": "aura",
      "content": "I understand you are experiencing discomfort with your knee. I have documented this clinical draft for Dr. Example and your Body Map. Please review and click Confirm to record it into your permanent medical history.",
      "timestamp": "11:15 AM",
      "structuredDraft": {
        "type": "symptom",
        "data": {
          "regionId": "knee-r",
          "regionName": "Right Knee",
          "anatomicalSide": "right",
          "painScore": 6,
          "painType": "dull-ache",
          "onsetDuration": "Recent onset",
          "frequency": "on-movement",
          "aggravatingFactors": "Mobility & weight bearing",
          "relievingFactors": "Rest, warm compress",
          "status": "monitoring",
          "notes": "My right knee is feeling stiff again when taking stairs."
        },
        "confirmed": false,
        "status": "pending"
      },
      "attachments": []
    }
  ]
  ```

#### 7.3 Send Message to Aura
- **Method & Path**: `POST /api/v1/aura/conversations/{id}/messages`
- **Auth Required**: Yes (Bearer JWT)
- **Owning Tables**: `chat_messages`, `chat_conversations`
- **Frontend Integration**: `auraService.sendMessage()` in `AuraPage.tsx`
- **Request Schema**:
  ```json
  {
    "content": "My right knee is hurting on stairs"
  }
  ```
- **Response Schema (Status `200 OK`)**:
  ```json
  {
    "userMsg": { "id": "msg_u_123", "sender": "user", "content": "...", "timestamp": "11:15 AM" },
    "auraMsg": {
      "id": "msg_a_124",
      "sender": "aura",
      "content": "...",
      "timestamp": "11:15 AM",
      "structuredDraft": { "type": "symptom", "data": {...}, "confirmed": false, "status": "pending" }
    }
  }
  ```

#### 7.4 Confirm Structured Symptom Draft
- **Method & Path**: `POST /api/v1/aura/messages/{id}/confirm-draft`
- **Auth Required**: Yes (Bearer JWT)
- **Owning Tables**: `chat_messages` (marks draft confirmed), `symptoms` (inserts new verified symptom)
- **Frontend Integration**: `auraService.confirmSymptomDraft()` in `AuraPage.tsx`
- **Response Schema (`Symptom`, Status `200 OK`)**: Returns newly created `Symptom` record.

---

### Module 8: AI Medical Report Analyzer & OCR Extraction

#### 8.1 List Medical Reports
- **Method & Path**: `GET /api/v1/reports`
- **Auth Required**: Yes (Bearer JWT)
- **Owning Tables**: `medical_reports`, `extracted_lab_values`
- **Frontend Integration**: `reportService.getReports()` in `ReportsPage.tsx`
- **Response Schema (`List[MedicalReport]`, Status `200 OK`)**:
  ```json
  [
    {
      "id": "rep_lipid_01",
      "title": "Comprehensive Lipid & Glycemic Panel",
      "category": "blood_test",
      "date": "2024-10-18",
      "labName": "Dr. Lal PathLabs, Saket",
      "doctorName": "Dr. Example",
      "fileUrl": "/uploads/reports/rep_lipid_01.pdf",
      "fileName": "LalPath_Lipid_Oct2024.pdf",
      "fileSize": "2.4 MB",
      "fileType": "pdf",
      "extractionStatus": "completed",
      "summaryNote": "Total Cholesterol (205 mg/dL) mildly elevated. HbA1c (6.6%) demonstrates stable long-term glycemic control.",
      "ocrRawText": "PATIENT: demo_user SHARMA | AGE: 68 | REF: DR. S.K. MEHRA...",
      "uploadedAt": "2024-10-18T14:30:00Z",
      "extractedValues": [
        {
          "name": "HbA1c (Glycated Hemoglobin)",
          "value": 6.6,
          "unit": "%",
          "referenceRange": "< 7.0 (Target for Seniors)",
          "status": "normal",
          "confidenceScore": 0.98
        },
        {
          "name": "Total Cholesterol",
          "value": 205,
          "unit": "mg/dL",
          "referenceRange": "< 200",
          "status": "high",
          "confidenceScore": 0.96
        }
      ]
    }
  ]
  ```

#### 8.2 Upload Medical Report Document
- **Method & Path**: `POST /api/v1/reports/upload`
- **Auth Required**: Yes (Bearer JWT)
- **Owning Tables**: `medical_reports`, `extracted_lab_values`
- **Frontend Integration**: `reportService.uploadReport()` in `ReportsPage.tsx`
- **Request Form-Data**:
  - `file`: Binary file (PDF or Image, max 10MB)
  - `category`: `blood_test` | `imaging` | `prescription` | `discharge_summary` | `cardiac`
- **Response Schema (`MedicalReport`, Status `201 Created`)**

#### 8.3 Update Medical Report Metadata / OCR Text
- **Method & Path**: `PATCH /api/v1/reports/{id}`
- **Auth Required**: Yes (Bearer JWT)
- **Owning Tables**: `medical_reports`, `extracted_lab_values`
- **Frontend Integration**: `reportService.updateReport()` in `ReportsPage.tsx`
- **Request Schema (`MedicalReportUpdate`)**: Partial update for `title`, `summaryNote`, `ocrRawText`, `extractedValues`.
- **Response Schema (`MedicalReport`, Status `200 OK`)**

#### 8.4 Delete Medical Report
- **Method & Path**: `DELETE /api/v1/reports/{id}`
- **Auth Required**: Yes (Bearer JWT)
- **Owning Tables**: `medical_reports`, `extracted_lab_values`
- **Frontend Integration**: `reportService.deleteReport()` in `ReportsPage.tsx`
- **Response Schema (Status `204 No Content`)**

---

### Module 9: Appointments & Clinical Reminders

#### 9.1 List Appointments
- **Method & Path**: `GET /api/v1/appointments`
- **Auth Required**: Yes (Bearer JWT)
- **Owning Tables**: `appointments`
- **Frontend Integration**: `appointmentService.getAppointments()` in `AppointmentsPage.tsx` & `DashboardPage.tsx`
- **Query Parameters**: `status` (`upcoming` | `completed` | `cancelled`)
- **Response Schema (`List[Appointment]`, Status `200 OK`)**:
  ```json
  [
    {
      "id": "apt_01",
      "doctorName": "Dr. Example",
      "specialty": "Senior Geriatrician & Cardiologist",
      "clinicHospital": "Max Super Speciality Hospital, Saket",
      "dateTime": "2026-11-09T11:00:00Z",
      "type": "in_person",
      "status": "upcoming",
      "purpose": "Follow-up blood pressure & medication titration check",
      "followUpReminder": true,
      "notes": "Carry past 30 days blood pressure & fasting blood sugar diary.",
      "prescriptionsProvided": ["Telmisartan 40mg", "Glimepiride 1mg"]
    }
  ]
  ```

#### 9.2 Schedule Appointment
- **Method & Path**: `POST /api/v1/appointments`
- **Auth Required**: Yes (Bearer JWT)
- **Owning Tables**: `appointments`
- **Frontend Integration**: `appointmentService.addAppointment()` in `AppointmentsPage.tsx`
- **Request Schema (`AppointmentCreate`)**
- **Response Schema (`Appointment`, Status `201 Created`)**

#### 9.3 Update Appointment
- **Method & Path**: `PATCH /api/v1/appointments/{id}`
- **Auth Required**: Yes (Bearer JWT)
- **Owning Tables**: `appointments`
- **Frontend Integration**: `appointmentService.updateAppointment()` in `AppointmentsPage.tsx`
- **Request Schema (`AppointmentUpdate`)**
- **Response Schema (`Appointment`, Status `200 OK`)**

#### 9.4 Delete Appointment
- **Method & Path**: `DELETE /api/v1/appointments/{id}`
- **Auth Required**: Yes (Bearer JWT)
- **Owning Tables**: `appointments`
- **Frontend Integration**: `appointmentService.deleteAppointment()` in `AppointmentsPage.tsx`
- **Response Schema (Status `204 No Content`)**

---

### Module 10: Emergency Contacts & SOS Dispatch Network

#### 10.1 List Emergency Contacts
- **Method & Path**: `GET /api/v1/emergency/contacts`
- **Auth Required**: Yes (Bearer JWT)
- **Owning Tables**: `emergency_contacts`
- **Frontend Integration**: `emergencyService.getContacts()` in `EmergencyPage.tsx`
- **Response Schema (`List[EmergencyContact]`, Status `200 OK`)**:
  ```json
  [
    {
      "id": "em_c_01",
      "name": "Caregiver Example",
      "relationship": "Son & Primary Caregiver",
      "phone": "+91 00000 00001",
      "altPhone": "+91 00000 00002",
      "isPrimary": true,
      "address": "Example Address, New Delhi",
      "canReceiveSOS": true,
      "whatsappEnabled": true
    }
  ]
  ```

#### 10.2 Add Emergency Contact
- **Method & Path**: `POST /api/v1/emergency/contacts`
- **Auth Required**: Yes (Bearer JWT)
- **Owning Tables**: `emergency_contacts`
- **Frontend Integration**: `emergencyService.addContact()` in `EmergencyPage.tsx`
- **Request Schema (`EmergencyContactCreate`)**
- **Response Schema (`EmergencyContact`, Status `201 Created`)**

#### 10.3 Update Emergency Contact
- **Method & Path**: `PATCH /api/v1/emergency/contacts/{id}`
- **Auth Required**: Yes (Bearer JWT)
- **Owning Tables**: `emergency_contacts`
- **Frontend Integration**: `emergencyService.updateContact()` in `EmergencyPage.tsx`
- **Request Schema (`EmergencyContactUpdate`)**
- **Response Schema (`EmergencyContact`, Status `200 OK`)**

#### 10.4 Delete Emergency Contact
- **Method & Path**: `DELETE /api/v1/emergency/contacts/{id}`
- **Auth Required**: Yes (Bearer JWT)
- **Owning Tables**: `emergency_contacts`
- **Frontend Integration**: `emergencyService.deleteContact()` in `EmergencyPage.tsx`
- **Response Schema (Status `204 No Content`)**

#### 10.5 Trigger SOS Emergency Alert
- **Method & Path**: `POST /api/v1/emergency/sos`
- **Auth Required**: Yes (Bearer JWT)
- **Owning Tables**: `emergency_events`
- **Frontend Integration**: `emergencyService.triggerSOS()` (invoked from `SosModal.tsx` & `EmergencyPage.tsx`)
- **Request Schema**:
  ```json
  {
    "notes": "Elder emergency trigger from senior portal topbar action"
  }
  ```
- **Response Schema (`EmergencyEvent`, Status `201 Created`)**:
  ```json
  {
    "id": "evt_sos_20261104_01",
    "timestamp": "2026-11-04T12:05:00Z",
    "triggeredBy": "Demo User",
    "status": "active",
    "notifiedContacts": [
      "Caregiver Example (+91 00000 00001)",
      "Priya Sharma (+91 98188 54321)"
    ],
    "notes": "Elder emergency trigger from senior portal topbar action"
  }
  ```

#### 10.6 List SOS Emergency Audit Events
- **Method & Path**: `GET /api/v1/emergency/events`
- **Auth Required**: Yes (Bearer JWT)
- **Owning Tables**: `emergency_events`
- **Frontend Integration**: `emergencyService.getEvents()` in `EmergencyPage.tsx`
- **Response Schema (`List[EmergencyEvent]`, Status `200 OK`)**

#### 10.7 Resolve SOS Emergency Event
- **Method & Path**: `POST /api/v1/emergency/events/{id}/resolve`
- **Auth Required**: Yes (Bearer JWT)
- **Owning Tables**: `emergency_events`
- **Frontend Integration**: `emergencyService.resolveEvent()` in `EmergencyPage.tsx`
- **Response Schema (Status `200 OK`)**: Sets `status="resolved"`.

