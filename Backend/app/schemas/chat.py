from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import Field
from app.schemas.base import CamelModel


class StructuredDraft(CamelModel):
    type: str  # 'symptom', 'appointment', 'medication', 'check_in', 'reminder'
    data: Dict[str, Any]
    confirmed: bool = False
    status: str = "pending"  # 'pending', 'confirmed', 'discarded'
    action_id: Optional[str] = None


class ChatAttachment(CamelModel):
    type: str  # 'report', 'image'
    id: str
    name: str


class ChatMessageCreateRequest(CamelModel):
    content: str = Field(..., min_length=1, max_length=4000)
    conversation_id: Optional[str] = None
    language: Optional[str] = None


class ChatMessageResponse(CamelModel):
    id: str
    conversation_id: str
    sender: str  # 'user', 'aura', 'system'
    content: str
    timestamp: str
    structured_draft: Optional[StructuredDraft] = None
    attachments: Optional[List[ChatAttachment]] = None


class ChatMessagePairResponse(CamelModel):
    user_msg: ChatMessageResponse
    aura_msg: ChatMessageResponse
    conversation_id: str
    pending_action_id: Optional[str] = None


class ChatConversationResponse(CamelModel):
    id: str
    title: str
    last_message_snippet: Optional[str] = None
    updated_at: datetime
    created_at: datetime


class ChatConversationDetailResponse(CamelModel):
    id: str
    title: str
    last_message_snippet: Optional[str] = None
    updated_at: datetime
    created_at: datetime
    messages: List[ChatMessageResponse] = []


class PendingActionResponse(CamelModel):
    id: str
    conversation_id: str
    action_type: str
    status: str
    payload: Dict[str, Any]
    preview: Dict[str, Any]
    expires_at: datetime
    confirmed_at: Optional[datetime] = None
    result_entity_id: Optional[str] = None
    result_entity_type: Optional[str] = None
    created_at: datetime


class ActionConfirmRequest(CamelModel):
    updates: Optional[Dict[str, Any]] = None


class ActionConfirmResponse(CamelModel):
    action_id: str
    status: str
    result_entity_id: Optional[str] = None
    result_entity_type: Optional[str] = None
    saved_record: Dict[str, Any] = Field(default_factory=dict)
    message: str


class ReportExplanationResponse(CamelModel):
    report_id: str
    title: str
    summary: str
    observations_explained: List[Dict[str, Any]] = Field(default_factory=list)
    general_guidance: List[str] = Field(default_factory=list)
    disclaimer: str


class ConversationStartRequest(CamelModel):
    language: Optional[str] = None
    title: Optional[str] = None
    mode: Optional[str] = "continuous"


class ConversationStartResponse(CamelModel):
    session_id: str
    title: str
    initial_message: ChatMessageResponse
    detected_language: str = "en"
    conversation_state: str = "LISTENING"


class ConversationMessageRequest(CamelModel):
    session_id: Optional[str] = Field(None, alias="sessionId")
    conversation_id: Optional[str] = Field(None, alias="conversationId")
    content: Optional[str] = None
    message: Optional[str] = None
    language: Optional[str] = None
    is_interruption: Optional[bool] = Field(False, alias="isInterruption")

    def get_text(self) -> str:
        text = self.content or self.message or ""
        return text.strip()


class ConversationMessageResponse(CamelModel):
    session_id: str
    user_message: ChatMessageResponse
    aura_message: ChatMessageResponse
    detected_language: str = "en"
    conversation_state: str = "RESPONDING"
    is_explicit_end: bool = False
    structured_draft: Optional[StructuredDraft] = None
    pending_action_id: Optional[str] = None
    action_result: Optional[Dict[str, Any]] = None


class ConversationEndRequest(CamelModel):
    session_id: Optional[str] = Field(None, alias="sessionId")
    conversation_id: Optional[str] = Field(None, alias="conversationId")
    reason: Optional[str] = None
    language: Optional[str] = None


class ConversationEndResponse(CamelModel):
    session_id: str
    success: bool = True
    conversation_state: str = "ENDED"
    farewell_message: str


