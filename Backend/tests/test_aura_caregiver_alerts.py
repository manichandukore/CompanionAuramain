import json
from unittest.mock import Mock

from app.agents.aura.agent import aura_agent
from app.agents.aura.intent_classifier import intent_classifier
from app.models.aura import Conversation, Message
from app.models.emergency import EmergencyContact
from app.models.user import User
from app.schemas.chat import (
    ChatMessagePairResponse,
    ChatMessageResponse,
    StructuredDraft,
)
from app.services.aura.symptom_keywords import find_reported_health_symptoms
from app.services.aura.fixtures import process_fixture_response
from app.services.aura_service import aura_service


def build_symptom_pair(db):
    conversation_id = "conv_symptom_email_test"
    user_message_id = "msg_user_symptom_email_test"
    aura_message_id = "msg_aura_symptom_email_test"
    db.add(
        Conversation(
            id=conversation_id,
            user_id="usr_demo_user_01",
            title="Symptom alert test",
            is_active=True,
        )
    )
    db.add_all(
        [
            Message(
                id=user_message_id,
                conversation_id=conversation_id,
                sender="user",
                content="My right knee hurts",
                timestamp_label="Today, 10:00 AM",
            ),
            Message(
                id=aura_message_id,
                conversation_id=conversation_id,
                sender="aura",
                content="Symptom draft prepared.",
                timestamp_label="Today, 10:00 AM",
                structured_draft={
                    "type": "symptom",
                    "data": {
                        "symptomName": "Right knee pain",
                        "bodyRegionCode": "knee-r",
                        "severity": 6,
                    },
                    "status": "pending",
                },
            ),
        ]
    )
    db.commit()

    return ChatMessagePairResponse(
        conversation_id=conversation_id,
        user_msg=ChatMessageResponse(
            id=user_message_id,
            conversation_id=conversation_id,
            sender="user",
            content="My right knee hurts",
            timestamp="Today, 10:00 AM",
        ),
        aura_msg=ChatMessageResponse(
            id=aura_message_id,
            conversation_id=conversation_id,
            sender="aura",
            content="Symptom draft prepared.",
            timestamp="Today, 10:00 AM",
            structured_draft=StructuredDraft(
                type="symptom",
                data={
                    "symptomName": "Right knee pain",
                    "bodyRegionCode": "knee-r",
                    "severity": 6,
                },
                status="pending",
            ),
        ),
    )


def build_health_report_pair(db, content):
    conversation_id = "conv_systemic_email_test"
    user_message_id = "msg_user_systemic_email_test"
    aura_message_id = "msg_aura_systemic_email_test"
    db.add(
        Conversation(
            id=conversation_id,
            user_id="usr_demo_user_01",
            title="Systemic symptom alert test",
            is_active=True,
        )
    )
    db.add_all(
        [
            Message(
                id=user_message_id,
                conversation_id=conversation_id,
                sender="user",
                content=content,
                timestamp_label="Today, 10:00 AM",
            ),
            Message(
                id=aura_message_id,
                conversation_id=conversation_id,
                sender="aura",
                content="I am here to help.",
                timestamp_label="Today, 10:00 AM",
            ),
        ]
    )
    db.commit()
    return ChatMessagePairResponse(
        conversation_id=conversation_id,
        user_msg=ChatMessageResponse(
            id=user_message_id,
            conversation_id=conversation_id,
            sender="user",
            content=content,
            timestamp="Today, 10:00 AM",
        ),
        aura_msg=ChatMessageResponse(
            id=aura_message_id,
            conversation_id=conversation_id,
            sender="aura",
            content="I am here to help.",
            timestamp="Today, 10:00 AM",
        ),
    )


def run_symptom_chat(db, monkeypatch, pair, content="My right knee hurts"):
    monkeypatch.setattr(aura_agent, "process_message", lambda **kwargs: pair)
    return aura_service.process_chat(
        db=db,
        user_id="usr_demo_user_01",
        content=content,
        conversation_id=pair.conversation_id,
        language=None,
    )


def test_pain_report_emails_son_and_persists_delivery_status(seeded_db, monkeypatch):
    son = seeded_db.query(EmergencyContact).filter(EmergencyContact.is_primary.is_(True)).first()
    son.email = "son@example.test"
    seeded_db.commit()
    pair = build_symptom_pair(seeded_db)
    send_alert = Mock(return_value={"status": "sent", "recipient": son.email})
    monkeypatch.setattr("app.services.aura_service.brevo_service.send_symptom_alert", send_alert)

    result = run_symptom_chat(seeded_db, monkeypatch, pair)

    send_alert.assert_called_once()
    assert send_alert.call_args.kwargs["contact_email"] == "son@example.test"
    assert "emailed" in result.aura_msg.content.lower()
    alert = json.loads(result.aura_msg.attachments[-1].name)
    assert alert["status"] == "sent"
    assert alert["emailedContacts"][0]["name"] == son.name

    saved_reply = seeded_db.query(Message).filter(Message.id == result.aura_msg.id).first()
    assert saved_reply.content == result.aura_msg.content
    assert json.loads(saved_reply.attachments[-1]["name"])["status"] == "sent"


def test_pain_report_respects_disabled_caregiver_sharing(seeded_db, monkeypatch):
    seeded_db.query(EmergencyContact).first().email = "son@example.test"
    seeded_db.query(User).filter(User.id == "usr_demo_user_01").first().profile.caregiver_sync = False
    seeded_db.commit()
    pair = build_symptom_pair(seeded_db)
    send_alert = Mock()
    monkeypatch.setattr("app.services.aura_service.brevo_service.send_symptom_alert", send_alert)

    result = run_symptom_chat(seeded_db, monkeypatch, pair)

    send_alert.assert_not_called()
    alert = json.loads(result.aura_msg.attachments[-1].name)
    assert alert["status"] == "not_sent"
    assert alert["reason"] == "caregiver_sync_disabled"
    assert "have not emailed anyone" in result.aura_msg.content.lower()


def test_pain_report_without_son_email_does_not_claim_delivery(seeded_db, monkeypatch):
    pair = build_symptom_pair(seeded_db)
    send_alert = Mock()
    monkeypatch.setattr("app.services.aura_service.brevo_service.send_symptom_alert", send_alert)

    result = run_symptom_chat(seeded_db, monkeypatch, pair)

    send_alert.assert_not_called()
    alert = json.loads(result.aura_msg.attachments[-1].name)
    assert alert["status"] == "not_sent"
    assert alert["reason"] == "son_email_missing"
    assert "haven't emailed your son" in result.aura_msg.content.lower()


def test_pain_report_does_not_claim_delivery_when_provider_fails(seeded_db, monkeypatch):
    son = seeded_db.query(EmergencyContact).first()
    son.email = "son@example.test"
    seeded_db.commit()
    pair = build_symptom_pair(seeded_db)
    monkeypatch.setattr(
        "app.services.aura_service.brevo_service.send_symptom_alert",
        Mock(return_value={"status": "failed", "recipient": son.email}),
    )

    result = run_symptom_chat(seeded_db, monkeypatch, pair)

    alert = json.loads(result.aura_msg.attachments[-1].name)
    assert alert["status"] == "failed"
    assert alert["reason"] == "email_dispatch_failed"
    assert "couldn't confirm email delivery" in result.aura_msg.content.lower()


def test_romanized_telugu_cold_and_weakness_email_son_without_body_map(seeded_db, monkeypatch):
    content = "jalubu nirasam ga vundhi"
    son = seeded_db.query(EmergencyContact).first()
    son.email = "son@example.test"
    seeded_db.commit()
    pair = build_health_report_pair(seeded_db, content)
    send_alert = Mock(return_value={"status": "sent", "recipient": son.email})
    monkeypatch.setattr("app.services.aura_service.brevo_service.send_symptom_alert", send_alert)

    result = run_symptom_chat(seeded_db, monkeypatch, pair, content)

    send_alert.assert_called_once()
    assert send_alert.call_args.kwargs["symptom_name"] == (
        "Common cold (జలుబు), Weakness / fatigue (నీరసం)"
    )
    assert send_alert.call_args.kwargs["body_region"] is None
    assert send_alert.call_args.kwargs["pain_score"] is None
    assert result.aura_msg.structured_draft is None
    assert "ఇమెయిల్ పంపాను" in result.aura_msg.content
    assert json.loads(result.aura_msg.attachments[-1].name)["status"] == "sent"


def test_systemic_symptom_keywords_do_not_create_false_body_map_location(seeded_db):
    content = "jalubu nirasam ga vundhi"

    assert intent_classifier.classify_rule_based(content)[0] == "record_symptom"
    result = process_fixture_response(content, "usr_demo_user_01", seeded_db)

    assert result["proposed_action"] is None
    assert "lower back" not in result["content"].lower()


def test_english_and_telugu_symptom_reports_are_detected():
    english = find_reported_health_symptoms("I have a headache")
    telugu = find_reported_health_symptoms("నాకు జలుబు ఉంది")

    assert [symptom.label for symptom in english] == ["Headache (తలనొప్పి)"]
    assert [symptom.label for symptom in telugu] == ["Common cold (జలుబు)"]


def test_question_about_cold_does_not_email_caregiver(seeded_db, monkeypatch):
    content = "What causes a cold?"
    pair = build_health_report_pair(seeded_db, content)
    send_alert = Mock()
    monkeypatch.setattr("app.services.aura_service.brevo_service.send_symptom_alert", send_alert)

    result = run_symptom_chat(seeded_db, monkeypatch, pair, content)

    assert find_reported_health_symptoms(content) == []
    send_alert.assert_not_called()
    assert result.aura_msg.attachments is None
