# Senior Citizens Wellness Platform (Senior Sathi)

**AI-Powered Elderly Wellness Management and Intelligent Healthcare Chatbot**

Package: Advanced Healthcare Standard  
Frontend Stack: React 18, TypeScript, Vite, Tailwind CSS, TanStack Query, Zustand, Lucide React, Recharts.  
Backend: Python FastAPI (Architecture-ready with mock persistence).

---

## 🌟 Overview

Senior Sathi is a dignified, elder-first healthcare web portal engineered specifically for senior adults (60+) and their watchful family care networks. Converted from high-fidelity clinical designs, the application adheres to **Editorial Clinical Modernism**: high-contrast typography, large 44px+ touch targets, calm medical teals (#006269 / #247C83), restrained status badges, and zero distracting animations.

---

## 🚀 Quick Start

### 1. Requirements
- Node.js >= 18.x
- npm >= 9.x

### 2. Installation
```bash
cd frontend
npm install
```

### 3. Environment Configuration
Copy `.env.example` to `.env`:
```env
VITE_API_BASE_URL=http://localhost:8000
VITE_USE_MOCK_API=true
VITE_APP_NAME="Senior Sathi"
VITE_APP_VERSION="2.4.0"
```

### 4. Running the Development Server
```bash
npm run dev
```

### 5. Production Build
```bash
npm run build
```

---

## 📋 Screen and Route Inventory

| Route | Screen Name | Key Features |
|---|---|---|
| `/login` | Login & Account Access | Dual-column trust pillars, remember me, senior authentication, demo credentials |
| `/register` | Senior Account Registration | Senior identity, age/city, linked caregiver details |
| `/forgot-password` | Access Recovery | OTP / verification code dispatch simulation |
| `/dashboard` | Smart Health Dashboard | Personalized greeting, AQI, check-in card, 4 metric cards, today's medicines, weekly trend chart, active symptom radar |
| `/aura` | Aura AI Clinical Companion | 3-column layout, message stream, structured symptom drafts with confirmation dialog, patient context |
| `/check-in` | Daily Health Check-In | Mood selection, sleep hours & quality, pain rating 0-10, BP, blood sugar, water tracker, log history |
| `/body-map` | Interactive Body Map | Anterior/Posterior SVG anatomical model, clickable zones, 0-10 pain entry, status filters (Monitoring, Attention, Resolved) |
| `/medications` | Medication Management | Today's timeline, mark taken/missed, add/edit prescription modal, stock & refill alerts |
| `/reports` | AI Medical Report Analyzer | Drag & drop PDF/image upload, OCR table with reference ranges & out-of-range flagging, OCR text editor, Ask Aura |
| `/analytics` | Health Analytics | 7/30/90-day filters, medication adherence bar chart, mood distribution pie chart, doctor summary download |
| `/appointments` | Appointments & Reminders | Upcoming & completed tabs, schedule consultation modal, doctor specialty, clinic, reminder alerts |
| `/emergency` | Emergency Contacts & SOS | Direct ambulance call (102/112), registered contact directory, Big Red SOS button with 5s countdown, audit trail |
| `/settings` | Profile & Accessibility | Font size adjuster (16px, 18px, 20px), High-Contrast toggle, Caregiver sync toggle, password update, demo data reset |
