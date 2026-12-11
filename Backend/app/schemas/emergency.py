from datetime import datetime, timezone
import re
from typing import Dict, List, Literal, Optional
from pydantic import AliasChoices, Field, field_validator
from app.schemas.base import CamelModel

SOSEventStatus = Literal["active", "caregiver_acknowledged", "resolved", "test_call"]


def validate_phone_number(v: Optional[str]) -> Optional[str]:
    if v is None:
        return None
    cleaned = re.sub(r"[\s\-\(\)]", "", v)
    if len(cleaned) < 5 or len(cleaned) > 20:
        raise ValueError("Phone number must contain between 5 and 20 valid characters/digits")
    return v.strip()


class EmergencyContactBase(CamelModel):
    name: str = Field(
        ...,
        min_length=2,
        max_length=128,
        description="Full name of emergency contact or caregiver",
    )
    relationship: str = Field(
        ...,
        min_length=2,
        max_length=64,
        description="Relationship to senior (e.g. Son, Daughter, Neighbor, Doctor)",
        validation_alias=AliasChoices("relationship", "relationship_name", "relationshipName"),
    )
    phone: str = Field(
        ...,
        min_length=5,
        max_length=32,
        description="Primary telephone or mobile number",
        validation_alias=AliasChoices("phone", "phone_number", "phoneNumber"),
    )
    email: Optional[str] = Field(
        default=None,
        max_length=128,
        description="Email address for emergency correspondence (optional)",
    )
    alt_phone: Optional[str] = Field(
        default=None,
        max_length=32,
        description="Secondary phone number (optional)",
        validation_alias=AliasChoices("alt_phone", "altPhone", "altPhoneNumber"),
    )
    is_primary: bool = Field(
        default=False,
        description="Whether this contact is the primary point of contact",
        validation_alias=AliasChoices("is_primary", "isPrimary"),
    )
    address: Optional[str] = Field(
        default=None,
        max_length=255,
        description="Physical residential or work address",
    )
    can_receive_sos: bool = Field(
        default=True,
        description="Whether this contact is marked for manual emergency coordination",
        validation_alias=AliasChoices("can_receive_sos", "canReceiveSOS", "canReceiveSos"),
    )
    whatsapp_enabled: bool = Field(
        default=True,
        description="Whether this contact uses WhatsApp",
        validation_alias=AliasChoices("whatsapp_enabled", "whatsappEnabled"),
    )

    @field_validator("phone")
    @classmethod
    def check_phone(cls, v: str) -> str:
        res = validate_phone_number(v)
        if not res:
            raise ValueError("Phone number cannot be empty")
        return res

    @field_validator("alt_phone")
    @classmethod
    def check_alt_phone(cls, v: Optional[str]) -> Optional[str]:
        return validate_phone_number(v)


class EmergencyContactCreateRequest(EmergencyContactBase):
    pass


class EmergencyContactUpdateRequest(CamelModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=128)
    relationship: Optional[str] = Field(
        default=None,
        min_length=2,
        max_length=64,
        validation_alias=AliasChoices("relationship", "relationship_name", "relationshipName"),
    )
    phone: Optional[str] = Field(
        default=None,
        min_length=5,
        max_length=32,
        validation_alias=AliasChoices("phone", "phone_number", "phoneNumber"),
    )
    email: Optional[str] = Field(default=None, max_length=128)
    alt_phone: Optional[str] = Field(
        default=None,
        max_length=32,
        validation_alias=AliasChoices("alt_phone", "altPhone", "altPhoneNumber"),
    )
    is_primary: Optional[bool] = Field(
        default=None,
        validation_alias=AliasChoices("is_primary", "isPrimary"),
    )
    address: Optional[str] = Field(default=None, max_length=255)
    can_receive_sos: Optional[bool] = Field(
        default=None,
        validation_alias=AliasChoices("can_receive_sos", "canReceiveSOS", "canReceiveSos"),
    )
    whatsapp_enabled: Optional[bool] = Field(
        default=None,
        validation_alias=AliasChoices("whatsapp_enabled", "whatsappEnabled"),
    )

    @field_validator("phone")
    @classmethod
    def check_phone(cls, v: Optional[str]) -> Optional[str]:
        return validate_phone_number(v)

    @field_validator("alt_phone")
    @classmethod
    def check_alt_phone(cls, v: Optional[str]) -> Optional[str]:
        return validate_phone_number(v)


class EmergencyContactResponse(CamelModel):
    id: str
    user_id: str
    name: str
    relationship: str = Field(validation_alias=AliasChoices("relationship_name", "relationship"))
    phone: str
    email: Optional[str] = None
    alt_phone: Optional[str] = None
    is_primary: bool
    address: Optional[str] = None
    can_receive_sos: bool
    whatsapp_enabled: bool
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class EmergencyHotline(CamelModel):
    name: str
    number: str
    description: str


class EmergencyGuidance(CamelModel):
    headline: str = "EMERGENCY PROTOCOL & CRITICAL HOTLINES"
    warning: str = (
        "IMPORTANT: Senior Sathi is a digital record-keeping companion. "
        "It DOES NOT automatically dispatch ambulances, place telephone calls, or send SMS alerts to caregivers."
    )
    package_limitations: str = (
        "Senior Sathi ₹8,500 Advanced Standard Package does not include automated telephony, "
        "GSM dispatch, or emergency services dispatch. All emergency notifications and calls must be placed directly by phone."
    )
    national_hotlines: List[EmergencyHotline] = [
        EmergencyHotline(
            name="National Emergency Helpline",
            number="112",
            description="Unified single emergency helpline across India for Medical, Police, and Fire dispatch",
        ),
        EmergencyHotline(
            name="Government Ambulance Service",
            number="102 / 108",
            description="Emergency medical transport and rapid response ambulance dispatch",
        ),
        EmergencyHotline(
            name="National Senior Citizen Helpline (Elder Line)",
            number="14567 / 1090",
            description="Toll-free national elder support, rescue, crisis intervention, and counseling",
        ),
    ]
    red_flag_symptoms: List[str] = [
        "Crushing chest pressure, tightness, or pain spreading to left arm, back, neck, or jaw",
        "Sudden acute breathlessness, inability to talk or catch breath at rest",
        "FAST stroke signs: Facial drooping, Arm or leg weakness, Slurred or garbled speech",
        "Sudden acute loss of consciousness, fainting, or severe unsteadiness with head trauma",
        "Severe, uncontrollable bleeding or sudden severe acute abdominal pain",
    ]
    immediate_steps: List[str] = [
        "Immediately dial 112 or 108 from your telephone or ask someone nearby to dial immediately.",
        "Alert nearby neighbors, family members, or building security guards right away.",
        "Sit or lie down safely to prevent falls; do not attempt to stand up, walk, or drive alone.",
        "If you are alone in your room or house, unlock the front door so emergency responders can enter.",
    ]


class SOSEventCreateRequest(CamelModel):
    notes: Optional[str] = Field(
        default=None,
        description="Optional notes regarding the emergency situation",
    )
    triggered_by: Optional[str] = Field(
        default="Elder (Manual In-App Button)",
        validation_alias=AliasChoices("triggered_by", "triggeredBy"),
    )
    status: Optional[Literal["active", "test_call"]] = "active"


class SOSEventResponse(CamelModel):
    id: str
    user_id: str
    timestamp: datetime
    triggered_by: str
    status: SOSEventStatus
    notified_contacts: List[str] = []
    notes: Optional[str] = None
    resolved_at: Optional[datetime] = None
    created_at: Optional[datetime] = None
    guidance: Optional[EmergencyGuidance] = None


class DailySummarySendRequest(CamelModel):
    contact_ids: Optional[List[str]] = Field(
        default=None,
        description="Optional subset of emergency contact IDs to email; defaults to all contacts with an email address",
        validation_alias=AliasChoices("contact_ids", "contactIds"),
    )
    custom_note: Optional[str] = Field(
        default=None,
        max_length=1000,
        description="Optional personal note from the elder or caregiver included at the top of the email",
        validation_alias=AliasChoices("custom_note", "customNote"),
    )


class DailySummaryHighlight(CamelModel):
    category: str
    title: str
    status: str  # "good" | "attention" | "info"
    summary_line: str
    items: List[str] = []


class DailySummaryMetrics(CamelModel):
    doses_total: int = 0
    doses_taken: int = 0
    doses_upcoming: int = 0
    doses_missed: int = 0
    medications_added_today: int = 0
    checkins_today: int = 0
    new_pains_today: int = 0
    pain_changes_today: int = 0
    pains_resolved_today: int = 0
    active_pains_total: int = 0
    reports_added_today: int = 0
    report_updates_today: int = 0
    appointments_today: int = 0
    chat_messages_today: int = 0
    chatbot_actions_today: int = 0
    sos_events_today: int = 0


class DailySummaryContactInfo(CamelModel):
    id: str
    name: str
    relationship: str
    email: str
    phone: str
    is_primary: bool = False


class DailySummaryPreviewResponse(CamelModel):
    summary_date: str
    summary_date_label: str
    generated_at: str
    elder_name: str
    elder_phone: Optional[str] = None
    elder_city: Optional[str] = None
    headline: str
    plain_text_summary: str
    metrics: DailySummaryMetrics
    sections: List[DailySummaryHighlight] = []
    eligible_email_contacts: List[DailySummaryContactInfo] = []


class DailySummaryRecipientResult(CamelModel):
    contact_id: Optional[str] = None
    name: str
    relationship: Optional[str] = None
    email: str
    status: str
    message_id: Optional[str] = None
    error: Optional[str] = None


class DailySummarySendResponse(CamelModel):
    summary_date: str
    summary_date_label: str
    elder_name: str
    total_targeted: int
    sent_count: int
    simulated_count: int
    failed_count: int
    message: str
    recipients: List[DailySummaryRecipientResult] = []
    summary_preview: DailySummaryPreviewResponse

