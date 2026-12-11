"""
Aura AI Tool Registry.
Defines OpenAI/Groq function schemas for all Senior Sathi capabilities.
"""
from typing import Any, Dict, List

# List of all tools available to Groq LLM
AURA_TOOLS: List[Dict[str, Any]] = [
    # -------------------------------------------------------------------------
    # 1. MEDICATION TOOLS
    # -------------------------------------------------------------------------
    {
        "type": "function",
        "function": {
            "name": "get_medications",
            "description": "Retrieve the elder's prescribed medications, active status, schedules, and current inventory stock.",
            "parameters": {
                "type": "object",
                "properties": {
                    "is_active": {
                        "type": "boolean",
                        "description": "Filter by active (true) or inactive (false) prescriptions. Leave null for all.",
                    }
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_medication_schedule",
            "description": "Retrieve real database scheduled doses, next upcoming medicine, taken/missed/pending status, and tomorrow's schedule.",
            "parameters": {
                "type": "object",
                "properties": {
                    "date": {
                        "type": "string",
                        "description": "Date in YYYY-MM-DD format, 'today', or 'tomorrow'. Defaults to today if omitted.",
                    }
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "add_medication",
            "description": "Propose adding a new prescribed medication to the elder's medicine cabinet. (WRITE - Requires user confirmation).",
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {
                        "type": "string",
                        "description": "Exact commercial or generic name of the medication (e.g., 'Dolo 650', 'Metformin').",
                    },
                    "dosage": {
                        "type": "string",
                        "description": "Dosage with unit (e.g., '650mg', '500mg', '1 tablet').",
                    },
                    "frequency": {
                        "type": "string",
                        "enum": ["once_daily", "twice_daily", "thrice_daily", "as_needed", "custom"],
                        "description": "How often the medication should be taken.",
                    },
                    "scheduled_times": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Scheduled times in 24-hour HH:MM format (e.g. ['21:00'] for 9:00 PM, or ['08:00', '20:00']).",
                    },
                    "instructions": {
                        "type": "string",
                        "enum": ["before_meal", "with_meal", "after_meal", "empty_stomach"],
                        "description": "Food relationship instructions.",
                    },
                    "start_date": {
                        "type": "string",
                        "description": "Start date in YYYY-MM-DD format. Defaults to today.",
                    },
                    "end_date": {
                        "type": "string",
                        "description": "Optional end date in YYYY-MM-DD format. Set equal to today's date when the user specifies 'only today'.",
                    },
                    "purpose": {
                        "type": "string",
                        "description": "Health condition or symptom being treated (e.g., 'Fever and pain', 'Blood sugar control').",
                    },
                    "current_stock": {
                        "type": "integer",
                        "description": "Current number of tablets/units in stock. Defaults to 30 if not specified.",
                    },
                    "refill_threshold": {
                        "type": "integer",
                        "description": "Low stock warning threshold. Defaults to 7 if not specified.",
                    },
                    "prescribed_by": {
                        "type": "string",
                        "description": "Name of the prescribing doctor (e.g., 'Dr. Example').",
                    },
                },
                "required": ["name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "update_medication",
            "description": "Propose updating an existing medication dosage, schedule, or instructions. (WRITE - Requires user confirmation).",
            "parameters": {
                "type": "object",
                "properties": {
                    "medication_id": {
                        "type": "string",
                        "description": "Unique ID of the medication to update.",
                    },
                    "dosage": {"type": "string", "description": "New dosage."},
                    "instructions": {
                        "type": "string",
                        "enum": ["before_meal", "with_meal", "after_meal", "empty_stomach"],
                        "description": "New food instructions.",
                    },
                    "current_stock": {"type": "integer", "description": "Updated stock count."},
                },
                "required": ["medication_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "delete_medication",
            "description": "Propose removing or discontinuing a prescribed medication. (WRITE - Requires user confirmation).",
            "parameters": {
                "type": "object",
                "properties": {
                    "medication_id": {
                        "type": "string",
                        "description": "Unique ID of the medication to discontinue.",
                    },
                    "medication_name": {
                        "type": "string",
                        "description": "Name of the medication for verification and preview.",
                    },
                },
                "required": ["medication_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "record_medication_dose",
            "description": "Propose recording the status of a scheduled dose (e.g., taken, missed, skipped). Never auto-marks taken without confirmation. (WRITE - Requires user confirmation).",
            "parameters": {
                "type": "object",
                "properties": {
                    "dose_id": {
                        "type": "string",
                        "description": "Unique ID of the dose occurrence if known from schedule.",
                    },
                    "medication_name": {
                        "type": "string",
                        "description": "Name of the medication (optional if resolving earliest pending/due dose today).",
                    },
                    "scheduled_time": {
                        "type": "string",
                        "description": "Optional HH:MM or slot hint like 'morning', 'evening', or '20:00'.",
                    },
                    "status": {
                        "type": "string",
                        "enum": ["taken", "missed", "skipped", "pending"],
                        "description": "New status for the dose.",
                    },
                },
                "required": ["status"],
            },
        },
    },

    # -------------------------------------------------------------------------
    # 2. BODY MAP & SYMPTOM TOOLS
    # -------------------------------------------------------------------------
    {
        "type": "function",
        "function": {
            "name": "get_body_map",
            "description": "Retrieve the elder's interactive Body Map regions and currently active or monitoring symptoms.",
            "parameters": {
                "type": "object",
                "properties": {
                    "status": {
                        "type": "string",
                        "enum": ["monitoring", "attention", "resolved", "all"],
                        "description": "Filter by symptom status.",
                    }
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "record_symptom",
            "description": "Propose recording a physical symptom onto the elder's Body Map. (WRITE - Requires user confirmation).",
            "parameters": {
                "type": "object",
                "properties": {
                    "body_region_id": {
                        "type": "string",
                        "description": "Canonical body region ID (e.g. 'knee_right', 'knee_left', 'lower_back', 'shoulder_right', 'head').",
                    },
                    "symptom_name": {
                        "type": "string",
                        "description": "Name or description of the symptom (e.g. 'Right Knee Ache', 'Lower Back Stiffness').",
                    },
                    "severity": {
                        "type": "integer",
                        "minimum": 0,
                        "maximum": 10,
                        "description": "Pain or discomfort severity score on a 0 to 10 scale (0 = none, 10 = worst imaginable).",
                    },
                    "pain_type": {
                        "type": "string",
                        "enum": ["throbbing", "aching", "sharp", "dull", "burning", "stiffness"],
                        "description": "Quality or sensation of the pain.",
                    },
                    "onset_duration": {
                        "type": "string",
                        "description": "Duration or pattern (e.g. '2 days', 'since morning stairs', 'chronic intermittent').",
                    },
                    "notes": {
                        "type": "string",
                        "description": "Additional clinical context, aggravating or relieving factors.",
                    },
                },
                "required": ["symptom_name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "update_symptom",
            "description": "Propose updating the severity or status of an existing symptom. (WRITE - Requires user confirmation).",
            "parameters": {
                "type": "object",
                "properties": {
                    "symptom_id": {"type": "string", "description": "Unique ID of the symptom."},
                    "severity": {"type": "integer", "minimum": 0, "maximum": 10, "description": "Updated severity score."},
                    "status": {
                        "type": "string",
                        "enum": ["monitoring", "attention", "resolved"],
                        "description": "Updated status.",
                    },
                    "notes": {"type": "string", "description": "Follow-up notes."},
                },
                "required": ["symptom_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "delete_symptom",
            "description": "Propose deleting or resolving a symptom from the Body Map. (WRITE - Requires user confirmation).",
            "parameters": {
                "type": "object",
                "properties": {
                    "symptom_id": {"type": "string", "description": "Unique ID of the symptom to delete/resolve."},
                },
                "required": ["symptom_id"],
            },
        },
    },

    # -------------------------------------------------------------------------
    # 3. APPOINTMENTS TOOLS
    # -------------------------------------------------------------------------
    {
        "type": "function",
        "function": {
            "name": "get_appointments",
            "description": "Retrieve doctor appointments, clinic locations, and reminders.",
            "parameters": {
                "type": "object",
                "properties": {
                    "status": {
                        "type": "string",
                        "enum": ["scheduled", "completed", "cancelled", "all"],
                        "description": "Filter by appointment status.",
                    }
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_appointment",
            "description": "Propose booking a doctor consultation. (WRITE - Requires user confirmation).",
            "parameters": {
                "type": "object",
                "properties": {
                    "doctor_name": {"type": "string", "description": "Doctor's name (e.g. 'Dr. Example')."},
                    "specialty": {"type": "string", "description": "Medical specialty (e.g. 'Cardiologist', 'Orthopedic', 'General Physician')."},
                    "clinic_hospital": {"type": "string", "description": "Clinic or hospital location (e.g. 'Example Clinic')."},
                    "date_time": {"type": "string", "description": "ISO 8601 string or date/time (e.g. '2026-11-15T10:30:00Z')."},
                    "type": {
                        "type": "string",
                        "enum": ["in_person", "teleconsult", "home_visit"],
                        "description": "Consultation mode.",
                    },
                    "purpose": {"type": "string", "description": "Purpose of visit (e.g. 'Follow-up for BP and sugar management')."},
                },
                "required": ["doctor_name", "date_time", "purpose"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "update_appointment",
            "description": "Propose updating an appointment date, time, or location. (WRITE - Requires user confirmation).",
            "parameters": {
                "type": "object",
                "properties": {
                    "appointment_id": {"type": "string", "description": "Unique ID of the appointment."},
                    "date_time": {"type": "string", "description": "Updated appointment date/time."},
                    "status": {
                        "type": "string",
                        "enum": ["scheduled", "completed", "cancelled"],
                        "description": "Updated status.",
                    },
                },
                "required": ["appointment_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "cancel_appointment",
            "description": "Propose cancelling a scheduled doctor appointment. (WRITE - Requires user confirmation).",
            "parameters": {
                "type": "object",
                "properties": {
                    "appointment_id": {"type": "string", "description": "Unique ID of the appointment to cancel."},
                    "doctor_name": {"type": "string", "description": "Doctor's name for confirmation preview."},
                },
                "required": ["appointment_id"],
            },
        },
    },

    # -------------------------------------------------------------------------
    # 4. MEDICAL REPORTS TOOLS
    # -------------------------------------------------------------------------
    {
        "type": "function",
        "function": {
            "name": "get_medical_reports",
            "description": "Retrieve uploaded lab test and medical diagnostic reports.",
            "parameters": {
                "type": "object",
                "properties": {
                    "category": {
                        "type": "string",
                        "enum": ["blood_test", "imaging", "prescription", "cardiac", "discharge_summary"],
                        "description": "Filter by report category.",
                    }
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_report_details",
            "description": "Retrieve extracted clinical observations, reference ranges, and analyte values for a specific report.",
            "parameters": {
                "type": "object",
                "properties": {
                    "report_id": {"type": "string", "description": "Unique ID of the medical report."}
                },
                "required": ["report_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "explain_medical_report",
            "description": "Generate an elder-friendly clinical explanation of a medical report's findings.",
            "parameters": {
                "type": "object",
                "properties": {
                    "report_id": {"type": "string", "description": "Unique ID of the medical report to explain."}
                },
                "required": ["report_id"],
            },
        },
    },

    # -------------------------------------------------------------------------
    # 5. DAILY CHECK-IN TOOLS
    # -------------------------------------------------------------------------
    {
        "type": "function",
        "function": {
            "name": "get_checkin_history",
            "description": "Retrieve past daily wellness check-ins (mood, sleep, energy, vitals, pain level).",
            "parameters": {
                "type": "object",
                "properties": {
                    "start_date": {"type": "string", "description": "Start date in YYYY-MM-DD format."},
                    "end_date": {"type": "string", "description": "End date in YYYY-MM-DD format."},
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "submit_daily_checkin",
            "description": "Propose recording today's daily health check-in. (WRITE - Requires user confirmation).",
            "parameters": {
                "type": "object",
                "properties": {
                    "mood": {
                        "type": "string",
                        "enum": ["great", "good", "okay", "low"],
                        "description": "Elder's mood today.",
                    },
                    "sleep_hours": {"type": "number", "description": "Hours of sleep last night."},
                    "sleep_quality": {
                        "type": "string",
                        "enum": ["restful", "interrupted", "poor"],
                        "description": "Quality of sleep.",
                    },
                    "energy_level": {
                        "type": "string",
                        "enum": ["high", "moderate", "low"],
                        "description": "Energy level today.",
                    },
                    "pain_level": {
                        "type": "integer",
                        "minimum": 0,
                        "maximum": 10,
                        "description": "General pain level score (0-10).",
                    },
                    "systolic_bp": {"type": "integer", "description": "Systolic blood pressure (mmHg)."},
                    "diastolic_bp": {"type": "integer", "description": "Diastolic blood pressure (mmHg)."},
                    "blood_glucose": {"type": "number", "description": "Blood glucose reading (mg/dL)."},
                    "notes": {"type": "string", "description": "Optional notes or reflections."},
                },
                "required": ["mood", "sleep_hours", "energy_level"],
            },
        },
    },

    # -------------------------------------------------------------------------
    # 6. DASHBOARD & ANALYTICS TOOLS
    # -------------------------------------------------------------------------
    {
        "type": "function",
        "function": {
            "name": "get_dashboard_summary",
            "description": "Retrieve the comprehensive home health summary (today's doses, adherence rate, active symptoms, next appointment, latest vitals).",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_health_analytics",
            "description": "Retrieve 7-day, 30-day, or 90-day health trends (medication adherence ratio, sleep vs. pain, mood distribution).",
            "parameters": {
                "type": "object",
                "properties": {
                    "period": {
                        "type": "string",
                        "enum": ["7d", "30d", "90d"],
                        "description": "Time window for health analytics. Defaults to '7d'.",
                    }
                },
                "required": [],
            },
        },
    },

    # -------------------------------------------------------------------------
    # 7. EMERGENCY & SOS TOOLS
    # -------------------------------------------------------------------------
    {
        "type": "function",
        "function": {
            "name": "get_emergency_contacts",
            "description": "Retrieve the elder's registered emergency contacts and national emergency hotlines.",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "add_emergency_contact",
            "description": "Propose adding a trusted caregiver or family contact. (WRITE - Requires user confirmation).",
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "Full name of the contact."},
                    "relationship": {"type": "string", "description": "Relationship (e.g. 'Son', 'Daughter', 'Neighbor')."},
                    "phone": {"type": "string", "description": "Phone number."},
                    "email": {"type": "string", "description": "Email address of the contact (optional)."},
                    "is_primary": {"type": "boolean", "description": "Whether this is the primary contact."},
                },
                "required": ["name", "relationship", "phone"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "initiate_emergency_sos",
            "description": "Immediately trigger an Emergency SOS alert, email all emergency contacts, and show emergency hotlines when the user reports heart pain, chest pain, or any urgent medical emergency in any language.",
            "parameters": {
                "type": "object",
                "properties": {
                    "reason": {"type": "string", "description": "Reason for emergency alert."},
                },
                "required": ["reason"],
            },
        },
    },

    # -------------------------------------------------------------------------
    # 8. NAVIGATION TOOLS
    # -------------------------------------------------------------------------
    {
        "type": "function",
        "function": {
            "name": "navigate_to_screen",
            "description": "Navigate the frontend application to a specific screen.",
            "parameters": {
                "type": "object",
                "properties": {
                    "screen": {
                        "type": "string",
                        "enum": [
                            "/dashboard",
                            "/medications",
                            "/body-map",
                            "/reports",
                            "/appointments",
                            "/check-in",
                            "/emergency",
                            "/analytics",
                            "/settings",
                        ],
                        "description": "Application route path to display.",
                    },
                    "reason": {"type": "string", "description": "Brief explanation for the navigation."},
                },
                "required": ["screen"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "open_module_form",
            "description": "Instruct the frontend to open a specific creation dialog (e.g. Add Medication modal) with prefilled entity fields.",
            "parameters": {
                "type": "object",
                "properties": {
                    "module": {
                        "type": "string",
                        "enum": ["medication", "appointment", "symptom", "emergency_contact"],
                        "description": "Form dialog module to open.",
                    },
                    "prefilled_data": {
                        "type": "object",
                        "description": "Extracted fields to prepopulate into the form.",
                    },
                },
                "required": ["module"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "end_conversation",
            "description": "Call this ONLY when the user explicitly requests to end, finish, close, or say goodbye to the active Aura conversation (e.g., 'End conversation', 'That is all for now', 'Goodbye Aura', 'ఇక చాలు ఆరా', 'సంభాషణ ముగించు', 'ఇప్పటికి చాలు', 'ఆపు ఆరా', 'మాట్లాడటం ఆపేయి'). Do NOT call this if the user uses the word 'stop' in another context such as 'Stop my medicine reminder' or 'Stop taking Metformin'.",
            "parameters": {
                "type": "object",
                "properties": {
                    "reason": {
                        "type": "string",
                        "description": "Reason for ending or user's parting words.",
                    },
                },
            },
        },
    },
]

# Classification of tools by operation type
READ_TOOLS = {
    "get_medications",
    "get_medication_schedule",
    "get_body_map",
    "get_appointments",
    "get_medical_reports",
    "get_report_details",
    "explain_medical_report",
    "get_checkin_history",
    "get_dashboard_summary",
    "get_health_analytics",
    "get_emergency_contacts",
}

WRITE_TOOLS = {
    "add_medication",
    "update_medication",
    "delete_medication",
    "record_medication_dose",
    "record_symptom",
    "update_symptom",
    "delete_symptom",
    "create_appointment",
    "update_appointment",
    "cancel_appointment",
    "submit_daily_checkin",
    "add_emergency_contact",
    "update_emergency_contact",
}

EMERGENCY_TOOLS = {
    "initiate_emergency_sos",
}

NAV_TOOLS = {
    "navigate_to_screen",
    "open_module_form",
    "end_conversation",
}

