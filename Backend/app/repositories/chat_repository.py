from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session
from app.models.aura import Conversation, Message, PendingAction
from app.repositories.base import BaseRepository


class ConversationRepository(BaseRepository[Conversation, Any, Any]):
    def __init__(self):
        super().__init__(Conversation)

    def get_by_id(self, db: Session, id: Any) -> Optional[Conversation]:
        return self.get(db, id)

    def get_by_id_and_user(
        self, db: Session, conversation_id: str, user_id: str
    ) -> Optional[Conversation]:
        return (
            db.query(Conversation)
            .filter(
                Conversation.id == conversation_id,
                Conversation.user_id == user_id,
                Conversation.is_active.is_(True),
            )
            .first()
        )

    def list_by_user(
        self, db: Session, user_id: str, limit: int = 50
    ) -> List[Conversation]:
        return (
            db.query(Conversation)
            .filter(Conversation.user_id == user_id, Conversation.is_active.is_(True))
            .order_by(Conversation.updated_at.desc())
            .limit(limit)
            .all()
        )

    def get_or_create(
        self,
        db: Session,
        user_id: str,
        conversation_id: Optional[str] = None,
        default_title: str = "Aura Consultation",
    ) -> Conversation:
        if conversation_id:
            # Check if conversation exists by ID for this user (active or inactive)
            conv = (
                db.query(Conversation)
                .filter(Conversation.id == conversation_id, Conversation.user_id == user_id)
                .first()
            )
            if conv:
                if not conv.is_active:
                    conv.is_active = True
                    conv.updated_at = datetime.now(timezone.utc)
                    db.commit()
                    db.refresh(conv)
                return conv

        # If no conversation_id provided or not found, check if there's a recent active conversation
        conv = (
            db.query(Conversation)
            .filter(Conversation.user_id == user_id, Conversation.is_active.is_(True))
            .order_by(Conversation.updated_at.desc())
            .first()
        )
        if conv and not conversation_id:
            return conv

        new_conv = Conversation(
            user_id=user_id,
            title=default_title,
            last_message_snippet="",
            is_active=True,
        )
        if conversation_id:
            new_conv.id = conversation_id
        db.add(new_conv)
        db.commit()
        db.refresh(new_conv)
        return new_conv

    def create_conversation(
        self, db: Session, user_id: str, title: str = "Aura Consultation"
    ) -> Conversation:
        new_conv = Conversation(
            user_id=user_id,
            title=title,
            last_message_snippet="",
            is_active=True,
        )
        db.add(new_conv)
        db.commit()
        db.refresh(new_conv)
        return new_conv

    def update_snippet(
        self, db: Session, conversation_id: str, snippet: str
    ) -> Optional[Conversation]:
        conv = db.query(Conversation).filter(Conversation.id == conversation_id).first()
        if conv:
            conv.last_message_snippet = snippet[:255]
            conv.updated_at = datetime.now(timezone.utc)
            db.commit()
            db.refresh(conv)
        return conv

    def deactivate(self, db: Session, conversation_id: str, user_id: str) -> bool:
        conv = self.get_by_id_and_user(db, conversation_id, user_id)
        if conv:
            conv.is_active = False
            db.commit()
            return True
        return False


class MessageRepository(BaseRepository[Message, Any, Any]):
    def __init__(self):
        super().__init__(Message)

    def list_by_conversation(
        self, db: Session, conversation_id: str, limit: int = 100
    ) -> List[Message]:
        return (
            db.query(Message)
            .filter(Message.conversation_id == conversation_id)
            .order_by(Message.created_at.asc())
            .limit(limit)
            .all()
        )

    def get_bounded_history(
        self, db: Session, conversation_id: str, limit: int = 10
    ) -> List[Message]:
        """Fetch last N messages in ascending chronological order for token-efficient LLM context."""
        recent_desc = (
            db.query(Message)
            .filter(Message.conversation_id == conversation_id)
            .order_by(Message.created_at.desc())
            .limit(limit)
            .all()
        )
        return sorted(recent_desc, key=lambda m: m.created_at)

    def create_message(
        self,
        db: Session,
        conversation_id: str,
        sender: str,
        content: str,
        timestamp_label: str,
        structured_draft: Optional[dict] = None,
        attachments: Optional[list] = None,
    ) -> Message:
        msg = Message(
            conversation_id=conversation_id,
            sender=sender,
            content=content,
            timestamp_label=timestamp_label,
            structured_draft=structured_draft,
            attachments=attachments,
        )
        db.add(msg)
        db.commit()
        db.refresh(msg)
        return msg

    def update_response_content_and_attachments(
        self,
        db: Session,
        message_id: str,
        content: str,
        attachments: Optional[list],
    ) -> Optional[Message]:
        msg = db.query(Message).filter(Message.id == message_id).first()
        if not msg:
            return None
        msg.content = content
        msg.attachments = attachments
        db.commit()
        db.refresh(msg)
        return msg

    def update_structured_draft(
        self, db: Session, message_id: str, draft: dict
    ) -> Optional[Message]:
        msg = db.query(Message).filter(Message.id == message_id).first()
        if msg:
            msg.structured_draft = draft
            db.commit()
            db.refresh(msg)
        return msg


class PendingActionRepository(BaseRepository[PendingAction, Any, Any]):
    def __init__(self):
        super().__init__(PendingAction)

    def get_by_id_and_user(
        self, db: Session, action_id: str, user_id: str
    ) -> Optional[PendingAction]:
        return (
            db.query(PendingAction)
            .filter(PendingAction.id == action_id, PendingAction.user_id == user_id)
            .first()
        )

    def get_by_message_id_and_user(
        self, db: Session, message_id: str, user_id: str
    ) -> Optional[PendingAction]:
        return (
            db.query(PendingAction)
            .filter(
                PendingAction.message_id == message_id,
                PendingAction.user_id == user_id,
            )
            .order_by(PendingAction.created_at.desc())
            .first()
        )

    def list_pending_by_user(
        self, db: Session, user_id: str
    ) -> List[PendingAction]:
        return (
            db.query(PendingAction)
            .filter(
                PendingAction.user_id == user_id,
                PendingAction.status == "pending",
            )
            .all()
        )

    def create_action(
        self,
        db: Session,
        user_id: str,
        conversation_id: str,
        action_type: str,
        payload: dict,
        preview: dict,
        expires_at: datetime,
        message_id: Optional[str] = None,
    ) -> PendingAction:
        action = PendingAction(
            user_id=user_id,
            conversation_id=conversation_id,
            message_id=message_id,
            action_type=action_type,
            status="pending",
            payload=payload,
            preview=preview,
            expires_at=expires_at,
        )
        db.add(action)
        db.commit()
        db.refresh(action)
        return action

    def update_status(
        self,
        db: Session,
        action: PendingAction,
        status: str,
        result_entity_id: Optional[str] = None,
        result_entity_type: Optional[str] = None,
        confirmed_at: Optional[datetime] = None,
    ) -> PendingAction:
        action.status = status
        if result_entity_id:
            action.result_entity_id = result_entity_id
        if result_entity_type:
            action.result_entity_type = result_entity_type
        if confirmed_at:
            action.confirmed_at = confirmed_at
        db.commit()
        db.refresh(action)
        return action


conversation_repository = ConversationRepository()
message_repository = MessageRepository()
pending_action_repository = PendingActionRepository()

