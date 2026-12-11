import pytest
from datetime import date, timedelta
from fastapi import status
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.medication import Medication, Schedule, Dose
from app.models.appointment import Appointment
from app.models.user import User


@pytest.fixture
def auth_headers(client: TestClient, seeded_db: Session):
    login_res = client.post(
        "/api/v1/auth/login",
        json={"identifier": "senior@example.com", "password": "Demo-Only-Change-Me!"},
    )
    assert login_res.status_code == status.HTTP_200_OK
    return {"Authorization": f"Bearer {login_res.json()['accessToken']}"}


@pytest.fixture
def second_user_headers(client: TestClient, db: Session):
    reg_payload = {
        "name": "Ramesh Kumar",
        "email": "ramesh.kumar@example.com",
        "phone": "+91 98765 44332",
        "age": 68,
        "gender": "Male",
        "city": "Bengaluru",
        "password": "StrongPassword123#",
    }
    reg_res = client.post("/api/v1/auth/register", json=reg_payload)
    assert reg_res.status_code == status.HTTP_201_CREATED
    return {"Authorization": f"Bearer {reg_res.json()['accessToken']}"}


def test_start_continuous_conversation(client: TestClient, auth_headers):
    resp = client.post(
        "/api/v1/aura/conversation/start",
        json={"language": "en", "mode": "continuous"},
        headers=auth_headers,
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert "sessionId" in data
    assert data["conversationState"] == "LISTENING"
    assert "Demo" in data["initialMessage"]["content"]
    assert "what would you like to talk about" in data["initialMessage"]["content"].lower()


def test_start_continuous_conversation_telugu(client: TestClient, auth_headers):
    resp = client.post(
        "/api/v1/aura/conversation/start",
        json={"language": "te", "mode": "continuous"},
        headers=auth_headers,
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["detectedLanguage"] == "te"
    assert data["conversationState"] == "LISTENING"
    assert "వింటున్నాను" in data["initialMessage"]["content"]


def test_continuous_flow_telugu_headache_and_followup(client: TestClient, auth_headers):
    # 1. Start session
    start_resp = client.post(
        "/api/v1/aura/conversation/start",
        json={"language": "te"},
        headers=auth_headers,
    )
    session_id = start_resp.json()["sessionId"]

    # 2. Speak headache in Telugu
    msg1_resp = client.post(
        "/api/v1/aura/conversation/message",
        json={
            "sessionId": session_id,
            "content": "నాకు ఈరోజు తలనొప్పిగా ఉంది.",
            "language": "te",
        },
        headers=auth_headers,
    )
    assert msg1_resp.status_code == 200, msg1_resp.text
    data1 = msg1_resp.json()
    assert data1["detectedLanguage"] == "te"
    assert data1["conversationState"] == "RESPONDING"
    assert not data1["isExplicitEnd"]

    # 3. Follow-up in Telugu: "ఉదయం నుంచి"
    msg2_resp = client.post(
        "/api/v1/aura/conversation/message",
        json={
            "sessionId": session_id,
            "content": "ఉదయం నుంచి.",
            "language": "te",
        },
        headers=auth_headers,
    )
    assert msg2_resp.status_code == 200, msg2_resp.text
    data2 = msg2_resp.json()
    assert data2["detectedLanguage"] == "te"
    assert data2["conversationState"] == "RESPONDING"
    assert not data2["isExplicitEnd"]


def test_continuous_flow_english_medicines_and_contextual_it(client: TestClient, auth_headers):
    # 1. Start session
    start_resp = client.post("/api/v1/aura/conversation/start", json={"language": "en"}, headers=auth_headers)
    session_id = start_resp.json()["sessionId"]

    # 2. User asks what medicines to take
    msg1_resp = client.post(
        "/api/v1/aura/conversation/message",
        json={
            "sessionId": session_id,
            "content": "What medicines should I take today?",
            "language": "en",
        },
        headers=auth_headers,
    )
    assert msg1_resp.status_code == 200
    data1 = msg1_resp.json()
    assert data1["detectedLanguage"] == "en"
    assert data1["conversationState"] == "RESPONDING"

    # 3. Follow-up referring to "it": "What time should I take it?"
    msg2_resp = client.post(
        "/api/v1/aura/conversation/message",
        json={
            "sessionId": session_id,
            "content": "What time should I take it?",
            "language": "en",
        },
        headers=auth_headers,
    )
    assert msg2_resp.status_code == 200
    data2 = msg2_resp.json()
    assert data2["conversationState"] == "RESPONDING"
    assert not data2["isExplicitEnd"]


def test_mixed_language_code_mixing(client: TestClient, auth_headers):
    start_resp = client.post("/api/v1/aura/conversation/start", json={}, headers=auth_headers)
    session_id = start_resp.json()["sessionId"]

    # Mixed Telugu-English query
    resp = client.post(
        "/api/v1/aura/conversation/message",
        json={
            "sessionId": session_id,
            "content": "Aura, na next appointment eppudu undi?",
        },
        headers=auth_headers,
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["conversationState"] == "RESPONDING"
    content = data["auraMessage"]["content"]
    assert "appointment" in content.lower() or "అపాయింట్‌మెంట్" in content or "డాక్టర్" in content or "doctor" in content.lower()


def test_explicit_conversation_ending_telugu(client: TestClient, auth_headers):
    start_resp = client.post("/api/v1/aura/conversation/start", json={"language": "te"}, headers=auth_headers)
    session_id = start_resp.json()["sessionId"]

    resp = client.post(
        "/api/v1/aura/conversation/message",
        json={
            "sessionId": session_id,
            "content": "సంభాషణ ముగించు",
            "language": "te",
        },
        headers=auth_headers,
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["conversationState"] == "ENDED"
    assert data["isExplicitEnd"] is True
    assert "జాగ్రత్త" in data["auraMessage"]["content"] or "సంతోషం" in data["auraMessage"]["content"]


def test_explicit_conversation_ending_english(client: TestClient, auth_headers):
    start_resp = client.post("/api/v1/aura/conversation/start", json={"language": "en"}, headers=auth_headers)
    session_id = start_resp.json()["sessionId"]

    resp = client.post(
        "/api/v1/aura/conversation/message",
        json={
            "sessionId": session_id,
            "content": "That's all for now. Goodbye Aura!",
            "language": "en",
        },
        headers=auth_headers,
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["conversationState"] == "ENDED"
    assert data["isExplicitEnd"] is True
    assert "goodbye" in data["auraMessage"]["content"].lower() or "care" in data["auraMessage"]["content"].lower()


def test_stop_in_medical_context_does_not_end_conversation(client: TestClient, auth_headers):
    start_resp = client.post("/api/v1/aura/conversation/start", json={"language": "en"}, headers=auth_headers)
    session_id = start_resp.json()["sessionId"]

    # "Stop my medicine reminder" must NOT end the conversation!
    resp = client.post(
        "/api/v1/aura/conversation/message",
        json={
            "sessionId": session_id,
            "content": "Stop my medicine reminder for 8 PM",
            "language": "en",
        },
        headers=auth_headers,
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["conversationState"] != "ENDED"
    assert data["isExplicitEnd"] is False


def test_post_conversation_end_endpoint(client: TestClient, auth_headers):
    start_resp = client.post("/api/v1/aura/conversation/start", json={"language": "en"}, headers=auth_headers)
    session_id = start_resp.json()["sessionId"]

    resp = client.post(
        "/api/v1/aura/conversation/end",
        json={"sessionId": session_id, "reason": "User clicked end"},
        headers=auth_headers,
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["success"] is True
    assert data["conversationState"] == "ENDED"
    assert "farewellMessage" in data


def test_conversation_user_isolation(client: TestClient, auth_headers, second_user_headers):
    # User 1 starts conversation
    resp1 = client.post("/api/v1/aura/conversation/start", json={"language": "en"}, headers=auth_headers)
    session_id1 = resp1.json()["sessionId"]

    # User 2 attempts to send a message in User 1's conversation session
    resp2 = client.post(
        "/api/v1/aura/conversation/message",
        json={
            "sessionId": session_id1,
            "content": "Hello in someone else's session",
        },
        headers=second_user_headers,
    )
    # Must reject with 404 or 403 (unauthorized access to conversation)
    assert resp2.status_code in [403, 404]

    # User 2 attempts to fetch User 1's conversation detail
    resp3 = client.get(f"/api/v1/aura/conversation/{session_id1}", headers=second_user_headers)
    assert resp3.status_code in [403, 404]
