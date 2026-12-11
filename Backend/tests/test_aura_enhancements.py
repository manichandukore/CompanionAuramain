from datetime import date
import json
from unittest.mock import patch
from fastapi import status


def _auth_headers(client):
    login_res = client.post(
        "/api/v1/auth/login",
        json={"identifier": "senior@example.com", "password": "Demo-Only-Change-Me!"},
    )
    assert login_res.status_code == status.HTTP_200_OK
    token = login_res.json()["accessToken"]
    return {"Authorization": f"Bearer {token}"}


def test_sos_and_heart_pain_dispatch_email_alerts_with_profile(client, seeded_db):
    headers = _auth_headers(client)

    # Register one eligible email contact and one opted-out contact
    c1 = client.post(
        "/api/v1/emergency-contacts",
        headers=headers,
        json={
            "name": "Caregiver Example",
            "relationship": "Son",
            "phone": "+91 00000 00001",
            "email": "rahul.alert@example.com",
            "canReceiveSOS": True,
        },
    )
    assert c1.status_code == status.HTTP_201_CREATED

    c2 = client.post(
        "/api/v1/emergency-contacts",
        headers=headers,
        json={
            "name": "Neighbor OptOut",
            "relationship": "Neighbor",
            "phone": "+91 98101 11111",
            "email": "optout@example.com",
            "canReceiveSOS": False,
        },
    )
    assert c2.status_code == status.HTTP_201_CREATED

    with patch("app.services.emergency_service.brevo_service.send_sos_alerts_batch") as mock_send:
        mock_send.return_value = {"sent": 1, "failed": 0, "skipped": 0}
        res = client.post("/api/v1/aura/chat", json={"content": "SOS."}, headers=headers)

    assert res.status_code == status.HTTP_200_OK
    data = res.json()
    aura_msg = data["auraMsg"]
    content = aura_msg["content"]
    assert data["pendingActionId"] is None
    assert "112" in content
    assert "102 / 108" in content
    assert "14567" in content
    assert "does NOT automatically dispatch ambulances" in content
    assert "Caregiver Example" in content
    assert "rahul.alert@example.com" in content
    assert "optout@example.com" not in content

    assert mock_send.call_count == 1
    call_kwargs = mock_send.call_args.kwargs
    assert call_kwargs["elder_name"] == "Demo User"
    assert call_kwargs["elder_address"] == "New Delhi"
    assert [c["email"] for c in call_kwargs["contacts"]] == ["rahul.alert@example.com"]

    # Attachment carries emailed contact metadata for UI rendering
    attachments = aura_msg.get("attachments") or []
    sos_att = next((a for a in attachments if a["type"] == "sos"), None)
    assert sos_att is not None
    meta = json.loads(sos_att["name"])
    assert len(meta["emailedContacts"]) == 1
    assert meta["emailedContacts"][0]["email"] == "rahul.alert@example.com"

    # Heart pain triggers the same emergency auto-email alert flow
    with patch("app.services.emergency_service.brevo_service.send_sos_alerts_batch") as mock_heart:
        mock_heart.return_value = {"sent": 1, "failed": 0, "skipped": 0}
        heart_res = client.post(
            "/api/v1/aura/chat",
            json={"content": "I have sudden heart pain right now"},
            headers=headers,
        )
    assert heart_res.status_code == status.HTTP_200_OK
    assert mock_heart.call_count == 1
    assert "112" in heart_res.json()["auraMsg"]["content"]

    # Harmless navigation query must NOT trigger emergency SOS
    with patch("app.services.emergency_service.brevo_service.send_sos_alerts_batch") as mock_nav:
        nav_res = client.post(
            "/api/v1/aura/chat",
            json={"content": "Open emergency contacts"},
            headers=headers,
        )
    assert nav_res.status_code == status.HTTP_200_OK
    assert mock_nav.call_count == 0
    nav_attachments = nav_res.json()["auraMsg"].get("attachments") or []
    assert not any(a.get("type") == "sos" for a in nav_attachments)


def test_smart_prediction_and_inline_draft_edits_on_confirm(client, seeded_db):
    headers = _auth_headers(client)

    # 1. Simple "Add headache to body map" immediately predicts defaults & creates editable draft
    sym_res = client.post(
        "/api/v1/aura/chat",
        json={"content": "Add headache to body map"},
        headers=headers,
    )
    assert sym_res.status_code == status.HTTP_200_OK
    sym_data = sym_res.json()
    action_id = sym_data["pendingActionId"]
    assert action_id is not None
    draft = sym_data["auraMsg"]["structuredDraft"]
    assert draft["type"] == "symptom"
    assert draft["data"]["bodyRegionCode"] == "head"

    # 2. Elder edits draft values directly in card and confirms
    confirm_res = client.post(
        f"/api/v1/chat/actions/{action_id}/confirm",
        json={
            "updates": {
                "symptomName": "Migraine Headache",
                "bodyRegionCode": "head",
                "severity": 8,
                "painType": "throbbing",
                "onsetDuration": "Since morning",
                "notes": "Sensitive to bright light",
            }
        },
        headers=headers,
    )
    assert confirm_res.status_code == status.HTTP_200_OK
    conf_data = confirm_res.json()
    assert conf_data["status"] == "confirmed"
    saved = conf_data["savedRecord"]
    assert saved["regionId"] == "head"
    assert saved["symptomName"] == "Migraine Headache"
    assert saved["painScore"] == 8
    assert saved["painType"] == "throbbing"
    assert saved["onsetDuration"] == "Since morning"

    # Persisted chat message reflects the edited draft details
    conv_id = sym_data["conversationId"]
    msgs_res = client.get(f"/api/v1/aura/conversations/{conv_id}/messages", headers=headers)
    assert msgs_res.status_code == status.HTTP_200_OK
    confirmed_msg = next(m for m in msgs_res.json() if m.get("structuredDraft"))
    assert confirmed_msg["structuredDraft"]["confirmed"] is True
    assert confirmed_msg["structuredDraft"]["data"]["severity"] == 8
    assert confirmed_msg["structuredDraft"]["data"]["symptomName"] == "Migraine Headache"

    # 3. "Add dolo at 9:00 PM today" predicts dosage/frequency/instructions cleanly
    med_res = client.post(
        "/api/v1/aura/chat",
        json={"content": "Add dolo at 9:00 PM today only"},
        headers=headers,
    )
    assert med_res.status_code == status.HTTP_200_OK
    med_data = med_res.json()
    med_action_id = med_data["pendingActionId"]
    assert med_action_id is not None
    med_draft = med_data["auraMsg"]["structuredDraft"]
    assert med_draft["type"] == "medication"
    assert "Dolo" in med_draft["data"]["medicineName"]
    assert med_draft["data"]["dosage"] == "650mg"
    assert med_draft["data"]["scheduledTimes"] == ["21:00"]
    assert med_draft["data"]["endDate"] == date.today().isoformat()


def test_telugu_emergency_context_and_voice_language(client, seeded_db):
    headers = _auth_headers(client)

    # Register contact with email for SOS alert verification
    client.post(
        "/api/v1/emergency-contacts",
        headers=headers,
        json={
            "name": "Caregiver Example",
            "relationship": "Son",
            "phone": "+91 00000 00001",
            "email": "rahul.telugu@example.com",
            "canReceiveSOS": True,
        },
    )

    # 1. Telugu heart pain emergency script (NO manual language toggle!) -> auto-detects Telugu + email alert
    with patch("app.services.emergency_service.brevo_service.send_sos_alerts_batch") as mock_te_sos:
        mock_te_sos.return_value = {"sent": 1, "failed": 0, "skipped": 0}
        res = client.post(
            "/api/v1/aura/chat",
            json={"content": "నాకు గుండె నొప్పిగా ఉంది"},
            headers=headers,
        )
    assert res.status_code == status.HTTP_200_OK
    text_out = res.json()["auraMsg"]["content"]
    assert "అత్యవసర" in text_out
    assert "112" in text_out
    assert "102 / 108" in text_out
    assert mock_te_sos.call_count == 1
    assert [c["email"] for c in mock_te_sos.call_args.kwargs["contacts"]] == ["rahul.telugu@example.com"]

    # 2. Live Groq context auto-detects Telugu from Telugu script OR Romanized Telugu (Tenglish) without any toggle
    captured = {}

    def fake_chat_completion(messages, tools=None, tool_choice="auto"):
        captured["messages"] = messages
        return {
            "content": "",
            "tool_calls": [
                {
                    "id": "call_te_1",
                    "type": "function",
                    "function": {
                        "name": "record_symptom",
                        "arguments": json.dumps({
                            "body_region_id": "head",
                            "symptom_name": "Headache (తలనొప్పి)",
                            "severity": 4,
                            "pain_type": "dull",
                            "onset_duration": "Today",
                        }),
                    },
                }
            ],
        }

    with patch("app.agents.aura.agent.groq_client") as mock_groq:
        mock_groq.is_configured = True
        mock_groq.chat_completion.side_effect = fake_chat_completion
        chat_res = client.post(
            "/api/v1/aura/chat",
            json={"content": "నాకు తలనొప్పిగా ఉంది"},
            headers=headers,
        )

    assert chat_res.status_code == status.HTTP_200_OK
    system_prompt = captured["messages"][0]["content"]
    assert "Demo User" in system_prompt
    assert "New Delhi" in system_prompt
    assert "Dr. Example" in system_prompt
    assert "Active Medications:" in system_prompt
    assert "Detected Language: Telugu" in system_prompt

    pair = chat_res.json()
    assert pair["pendingActionId"] is not None
    assert "గారు" in pair["auraMsg"]["content"]
    assert pair["auraMsg"]["structuredDraft"]["data"]["bodyRegionCode"] == "head"

    # Romanized Telugu (Tenglish) also auto-detects Telugu without any toggle
    with patch("app.agents.aura.agent.groq_client") as mock_groq_te:
        mock_groq_te.is_configured = True
        mock_groq_te.chat_completion.side_effect = fake_chat_completion
        tenglish_res = client.post(
            "/api/v1/aura/chat",
            json={"content": "naku talanoppi ga undi"},
            headers=headers,
        )
    assert tenglish_res.status_code == status.HTTP_200_OK
    assert "గారు" in tenglish_res.json()["auraMsg"]["content"]

    # Switching straight back to English on the next turn auto-detects English cleanly
    with patch("app.agents.aura.agent.groq_client") as mock_groq_en:
        mock_groq_en.is_configured = True
        mock_groq_en.chat_completion.side_effect = fake_chat_completion
        en_res = client.post(
            "/api/v1/aura/chat",
            json={"content": "Add headache to body map"},
            headers=headers,
        )
    assert en_res.status_code == status.HTTP_200_OK
    assert "ji" in en_res.json()["auraMsg"]["content"]

    # 3. Voice transcription auto-detects Telugu or English when language is omitted
    from app.agents.aura.llm_client import groq_client as real_groq_client
    from unittest.mock import MagicMock

    with patch.object(type(real_groq_client), "is_stt_configured", new=True), \
         patch("app.core.config.settings.LLM_API_KEY", "gsk_test_dummy"), \
         patch("app.agents.aura.llm_client.httpx.Client") as mock_http_cls:
        fake_resp = MagicMock()
        fake_resp.status_code = 200
        fake_resp.json.return_value = {"text": "నాకు తలనొప్పిగా ఉంది", "language": "telugu"}
        mock_http_cls.return_value.__enter__.return_value.post.return_value = fake_resp

        stt_res = client.post(
            "/api/v1/aura/voice/transcribe",
            files={"file": ("voice.webm", b"WEBMfakebytes", "audio/webm")},
            headers=headers,
        )

    assert stt_res.status_code == status.HTTP_200_OK
    stt_data = stt_res.json()
    assert stt_data["language"] == "te"
    assert stt_data["text"] == "నాకు తలనొప్పిగా ఉంది"
    whisper_post_kwargs = mock_http_cls.return_value.__enter__.return_value.post.call_args.kwargs
    assert "language" not in whisper_post_kwargs["data"]
    assert whisper_post_kwargs["data"]["response_format"] == "verbose_json"


def test_voice_transcription_blocks_hindi_tamil_and_other_languages(client, seeded_db):
    from unittest.mock import MagicMock
    from app.agents.aura.llm_client import groq_client as real_groq_client

    headers = _auth_headers(client)

    def _mock_resp(payload):
        r = MagicMock()
        r.status_code = 200
        r.json.return_value = payload
        return r

    # 1. If Pass 1 detects Hindi (Devanagari), reject it and resolve strictly to Telugu or English
    with patch.object(type(real_groq_client), "is_stt_configured", new=True), \
         patch("app.core.config.settings.LLM_API_KEY", "gsk_test_dummy"), \
         patch("app.agents.aura.llm_client.httpx.Client") as mock_http:
        def post_by_lang(url, headers=None, files=None, data=None):
            lang = (data or {}).get("language")
            if lang == "te":
                return _mock_resp({
                    "text": "నాకు తలనొప్పిగా ఉంది",
                    "language": "telugu",
                    "segments": [{"avg_logprob": -0.22, "no_speech_prob": 0.01, "compression_ratio": 1.1}],
                })
            if lang == "en":
                return _mock_resp({
                    "text": "naku talanoppi",
                    "language": "english",
                    "segments": [{"avg_logprob": -0.68, "no_speech_prob": 0.05, "compression_ratio": 1.2}],
                })
            return _mock_resp({
                "text": "मुझे सिरदर्द है",
                "language": "hindi",
                "segments": [{"avg_logprob": -0.45, "no_speech_prob": 0.02, "compression_ratio": 1.1}],
            })

        mock_http.return_value.__enter__.return_value.post.side_effect = post_by_lang
        res_hi = client.post(
            "/api/v1/aura/voice/transcribe",
            files={"file": ("voice.webm", b"WEBMfakebytes", "audio/webm")},
            headers=headers,
        )

    assert res_hi.status_code == status.HTTP_200_OK
    hi_data = res_hi.json()
    assert hi_data["language"] == "te"
    assert hi_data["text"] == "నాకు తలనొప్పిగా ఉంది"

    # 2. If Pass 1 detects Tamil script, reject Tamil and keep strictly Telugu or English
    with patch.object(type(real_groq_client), "is_stt_configured", new=True), \
         patch("app.core.config.settings.LLM_API_KEY", "gsk_test_dummy"), \
         patch("app.agents.aura.llm_client.httpx.Client") as mock_http_ta:
        def post_tamil_pass1(url, headers=None, files=None, data=None):
            lang = (data or {}).get("language")
            if lang == "te":
                return _mock_resp({
                    "text": "మందులు ఎప్పుడు వేసుకోవాలి?",
                    "language": "telugu",
                    "segments": [{"avg_logprob": -0.24, "no_speech_prob": 0.02, "compression_ratio": 1.1}],
                })
            if lang == "en":
                return _mock_resp({
                    "text": "man do loo eppo",
                    "language": "english",
                    "segments": [{"avg_logprob": -0.75, "no_speech_prob": 0.04, "compression_ratio": 1.1}],
                })
            return _mock_resp({
                "text": "மருந்து எப்போது போட வேண்டும்",
                "language": "tamil",
                "segments": [{"avg_logprob": -0.40, "no_speech_prob": 0.02, "compression_ratio": 1.1}],
            })

        mock_http_ta.return_value.__enter__.return_value.post.side_effect = post_tamil_pass1
        res_ta = client.post(
            "/api/v1/aura/voice/transcribe",
            files={"file": ("voice.webm", b"WEBMfakebytes", "audio/webm")},
            headers=headers,
        )

    assert res_ta.status_code == status.HTTP_200_OK
    assert res_ta.json()["language"] == "te"
    assert res_ta.json()["text"] == "మందులు ఎప్పుడు వేసుకోవాలి?"

    # 3. If Pass 1 detects Hindi on spoken Indian-English phrase, binary compare selects English
    with patch.object(type(real_groq_client), "is_stt_configured", new=True), \
         patch("app.core.config.settings.LLM_API_KEY", "gsk_test_dummy"), \
         patch("app.agents.aura.llm_client.httpx.Client") as mock_http_en:
        def post_english_misdetect(url, headers=None, files=None, data=None):
            lang = (data or {}).get("language")
            if lang == "te":
                return _mock_resp({
                    "text": "డోలో సిక్స్ ఫిఫ్టీ",
                    "language": "telugu",
                    "segments": [{"avg_logprob": -0.62, "no_speech_prob": 0.04, "compression_ratio": 1.1}],
                })
            if lang == "en":
                return _mock_resp({
                    "text": "Add Dolo 650 at 9 PM",
                    "language": "english",
                    "segments": [{"avg_logprob": -0.14, "no_speech_prob": 0.01, "compression_ratio": 1.0}],
                })
            return _mock_resp({
                "text": "डोलो 650",
                "language": "hindi",
                "segments": [{"avg_logprob": -0.50, "no_speech_prob": 0.02, "compression_ratio": 1.0}],
            })

        mock_http_en.return_value.__enter__.return_value.post.side_effect = post_english_misdetect
        res_en = client.post(
            "/api/v1/aura/voice/transcribe",
            files={"file": ("voice.webm", b"WEBMfakebytes", "audio/webm")},
            headers=headers,
        )

    assert res_en.status_code == status.HTTP_200_OK
    assert res_en.json()["language"] == "en"
    assert res_en.json()["text"] == "Add Dolo 650 at 9 PM"

    # 4. Low-confidence 'english' guess when user spoke Telugu re-checks 'te' and switches to Telugu
    with patch.object(type(real_groq_client), "is_stt_configured", new=True), \
         patch("app.core.config.settings.LLM_API_KEY", "gsk_test_dummy"), \
         patch("app.agents.aura.llm_client.httpx.Client") as mock_http_low:
        def post_low_en(url, headers=None, files=None, data=None):
            lang = (data or {}).get("language")
            if lang == "te":
                return _mock_resp({
                    "text": "నాకు జ్వరంగా ఉంది",
                    "language": "telugu",
                    "segments": [{"avg_logprob": -0.20, "no_speech_prob": 0.01, "compression_ratio": 1.0}],
                })
            return _mock_resp({
                "text": "knock you jwar",
                "language": "english",
                "segments": [{"avg_logprob": -0.78, "no_speech_prob": 0.05, "compression_ratio": 1.2}],
            })

        mock_http_low.return_value.__enter__.return_value.post.side_effect = post_low_en
        res_low = client.post(
            "/api/v1/aura/voice/transcribe",
            files={"file": ("voice.webm", b"WEBMfakebytes", "audio/webm")},
            headers=headers,
        )

    assert res_low.status_code == status.HTTP_200_OK
    assert res_low.json()["language"] == "te"
    assert res_low.json()["text"] == "నాకు జ్వరంగా ఉంది"


def test_multilingual_and_llm_emergency_immediate_email_dispatch(client, seeded_db):
    headers = _auth_headers(client)

    c1 = client.post(
        "/api/v1/emergency-contacts",
        headers=headers,
        json={
            "name": "Caregiver Example",
            "relationship": "Son",
            "phone": "+91 00000 00001",
            "email": "rahul.alert@example.com",
            "canReceiveSOS": True,
        },
    )
    assert c1.status_code == status.HTTP_201_CREATED

    # 1. Multilingual emergency red-flag phrases immediately trigger SOS email dispatch
    emergency_phrases = [
        "నాకు గుండెల్లో నొప్పిగా ఉంది",
        "హార్ట్ పెయిన్ వస్తోంది",
        "मुझे दिल में दर्द हो रहा है",
        "நெஞ்சு வலி அதிகமாக உள்ளது",
        "This is an emergency please help",
    ]
    for phrase in emergency_phrases:
        with patch("app.services.emergency_service.brevo_service.send_sos_alerts_batch") as mock_send:
            mock_send.return_value = {"sent": 1, "failed": 0, "skipped": 0}
            res = client.post("/api/v1/aura/chat", json={"content": phrase}, headers=headers)
        assert res.status_code == status.HTTP_200_OK, f"Failed for phrase: {phrase}"
        data = res.json()
        assert data["pendingActionId"] is None
        assert mock_send.call_count == 1, f"SOS email was not dispatched for phrase: {phrase}"
        assert "112" in data["auraMsg"]["content"]
        attachments = data["auraMsg"].get("attachments") or []
        assert any(a.get("type") == "sos" for a in attachments)

    # 2. Harmless query mentioning emergency contacts must NOT trigger SOS dispatch
    with patch("app.services.emergency_service.brevo_service.send_sos_alerts_batch") as mock_nav:
        nav_res = client.post(
            "/api/v1/aura/chat",
            json={"content": "Open emergency contacts"},
            headers=headers,
        )
    assert nav_res.status_code == status.HTTP_200_OK
    assert mock_nav.call_count == 0

    # 3. Subtle phrasing routed through Groq LLM calling initiate_emergency_sos dispatches immediately
    def fake_emergency_tool_call(*args, **kwargs):
        return {
            "content": "",
            "tool_calls": [
                {
                    "id": "call_sos_1",
                    "type": "function",
                    "function": {
                        "name": "initiate_emergency_sos",
                        "arguments": json.dumps({
                            "reason": "Elder feels sudden weakness and faintness",
                            "severity": "critical",
                        }),
                    },
                }
            ],
        }

    with patch("app.agents.aura.agent.groq_client") as mock_groq, \
         patch("app.services.emergency_service.brevo_service.send_sos_alerts_batch") as mock_llm_send:
        mock_groq.is_configured = True
        mock_groq.chat_completion.side_effect = fake_emergency_tool_call
        mock_llm_send.return_value = {"sent": 1, "failed": 0, "skipped": 0}

        llm_res = client.post(
            "/api/v1/aura/chat",
            json={"content": "Something is very wrong right now, I might pass out"},
            headers=headers,
        )

    assert llm_res.status_code == status.HTTP_200_OK
    llm_data = llm_res.json()
    assert mock_groq.chat_completion.call_count == 1
    assert mock_llm_send.call_count == 1
    assert llm_data["pendingActionId"] is None
    assert "112" in llm_data["auraMsg"]["content"]
    llm_attachments = llm_data["auraMsg"].get("attachments") or []
    sos_att = next((a for a in llm_attachments if a.get("type") == "sos"), None)
    assert sos_att is not None
    meta = json.loads(sos_att["name"])
    assert [c["email"] for c in meta["emailedContacts"]] == ["rahul.alert@example.com"]

