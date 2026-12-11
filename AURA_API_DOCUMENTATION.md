# Senior Sathi – Aura AI API Documentation

## 1. Introduction & Architecture

The Aura AI API provides a unified conversational intelligence layer for Senior Sathi. It enables multi-modal (text and voice) interactions with clinical database records, manages two-phase action approvals, and steers client-side screen navigation.

### Base URLs
- Local Development: `http://localhost:8000/api/v1`
- Canonical Aura Prefix: `/api/v1/aura`
- Standard Chat Compatibility Prefix: `/api/v1/chat`

### Global Authentication & Security
- **Type**: Bearer JWT Token (`Authorization: Bearer <accessToken>`).
- **Refresh Strategy**: Handled via secure, HttpOnly, SameSite cookies (`senior_sathi_refresh_token`).
- **User Scope Isolation**: All queries enforce strict tenant scoping via `current_user.id` dependency injection. Users cannot access or confirm actions belonging to other users.

---

## 2. API Endpoints

### 2.1 Central Conversational Chat

#### `POST /api/v1/aura/chat` (and `POST /api/v1/chat/messages`)
Processes user queries through deterministic emergency screening, prompt injection defenses, Groq tool-calling reasoning, and the two-phase action pipeline.

- **Headers**:
  - `Authorization: Bearer <token>` (Required)
  - `X-Require-Live-LLM: true|false` (Optional, default: `false`). When `true`, enforces active Groq connection and returns `503 Service Unavailable` if credentials are not configured.

- **Request Body (`AuraChatRequest`)**:
  ```json
  {
    "content": "I have pain in my right knee, severity 6/10 for 3 days",
    "conversation_id": "conv_9b1deb4d"
  }
  ```

- **Response Body (`ChatMessagePairResponse`)**:
  ```json
  {
    "userMsg": {
      "id": "msg_user_123",
      "conversationId": "conv_9b1deb4d",
      "sender": "user",
      "content": "I have pain in my right knee, severity 6/10 for 3 days",
      "timestamp": "Today, 04:30 PM",
      "structuredDraft": null,
      "attachments": null
    },
    "auraMsg": {
      "id": "msg_aura_456",
      "conversationId": "conv_9b1deb4d",
      "sender": "aura",
      "content": "Namaste. I have noted your report of Right Knee Pain (severity 6/10, feeling dull-ache). Would you like me to record this on your Body Map and share it with your care team?",
      "timestamp": "Today, 04:30 PM",
      "structuredDraft": {
        "type": "symptom",
        "data": {
          "symptomName": "Right Knee Pain",
          "bodyRegion": "Right Knee",
          "bodyRegionCode": "knee-r",
          "severity": 6,
          "painType": "dull-ache",
          "duration": "3 days",
          "frequency": "intermittent",
          "actionId": "act_8a2e1d0c"
        },
        "confirmed": false,
        "status": "pending",
        "actionId": "act_8a2e1d0c"
      },
      "attachments": null
    },
    "conversationId": "conv_9b1deb4d",
    "pendingActionId": "act_8a2e1d0c"
  }
  ```

- **Emergency Medical Warning Response**:
  If the message contains acute red-flag keywords (e.g., "crushing chest pain", "slurred speech"), LLM processing is deterministically bypassed, returning:
  ```json
  {
    "auraMsg": {
      "content": "⚠️ URGENT HEALTH ALERT: Acute Cardiac / Chest Concern\n\nYou mentioned 'crushing chest pain'...\n\nPlease call 112 or 102/108 immediately.\n\n🛡️ IMPORTANT NOTICE: Senior Sathi is an AI wellness assistant and does NOT automatically dispatch ambulances...",
      "structuredDraft": null
    },
    "pendingActionId": null
  }
  ```

---

### 2.2 Two-Phase Action Confirmation Pipeline

#### `POST /api/v1/aura/actions/{action_id}/confirm` (and `POST /api/v1/chat/actions/{action_id}/confirm`)
Explicitly confirms and executes a proposed pending action. Revalidates data, verifies non-expiration (15-min TTL), checks tenant authorization, and commits the change to PostgreSQL.

- **Path Parameters**:
  - `action_id` (*string*, required): UUID of the pending action.

- **Response Body (`ActionConfirmResponse`)**:
  ```json
  {
    "status": "confirmed",
    "actionId": "act_8a2e1d0c",
    "resultEntityType": "symptom",
    "resultEntityId": "sym_901c23ef",
    "savedRecord": {
      "id": "sym_901c23ef",
      "regionId": "knee-r",
      "painScore": 6,
      "painType": "dull-ache",
      "status": "monitoring",
      "source": "aura_chat"
    },
    "message": "Action executed and synchronized successfully."
  }
  ```

- **Error Responses**:
  - `400 Bad Request`: "This action proposal has already been confirmed and executed."
  - `400 Bad Request`: "This action proposal has expired (15-minute window exceeded). Please request a new draft."
  - `403 Forbidden`: "Access denied to confirm this proposed action." (tenant isolation)
  - `404 Not Found`: "Action proposal not found."

#### `POST /api/v1/aura/actions/{action_id}/cancel` (and `POST /api/v1/chat/actions/{action_id}/cancel`)
Explicitly discards a pending action proposal without database modifications.

- **Response Body**:
  ```json
  {
    "status": "cancelled",
    "actionId": "act_8a2e1d0c",
    "message": "Proposed action was cancelled and discarded."
  }
  ```

#### `POST /api/v1/aura/messages/{message_id}/confirm-draft`
Frontend convenience route to confirm a draft directly from its associated message ID.

---

### 2.3 Conversation Session Management

#### `GET /api/v1/aura/conversations`
Lists all active conversation sessions for the authenticated elder.
- **Response**: Array of `ChatConversationResponse`.

#### `GET /api/v1/aura/conversations/{id}`
Retrieves complete message history for the given conversation ID.
- **Response**: `ChatConversationDetailResponse` with chronologically ordered `messages`.

#### `GET /api/v1/aura/conversations/{id}/messages`
Retrieves message array for conversation.

#### `POST /api/v1/aura/conversations/{id}/messages`
Appends a user message to the specified conversation and processes the reply.

#### `DELETE /api/v1/aura/conversations/{id}`
Soft-deactivates the conversation session.

---

### 2.4 Multi-Modal Voice Endpoints

#### `POST /api/v1/aura/voice/transcribe`
Transcribes recorded speech into text using Groq Whisper (`whisper-large-v3-turbo`).

- **Content-Type**: `multipart/form-data`
- **Form Data**:
  - `file`: Audio file (`.wav`, `.mp3`, `.m4a`, `.webm`).
- **Response Body**:
  ```json
  {
    "text": "What medicines do I need to take after lunch?",
    "language": "en",
    "duration": 3.4
  }
  ```
- **Error Responses**:
  - `400 Bad Request`: Empty audio file provided.
  - `503 Service Unavailable`: Whisper STT not configured (missing Groq API key).

#### `POST /api/v1/aura/voice/speak`
Synthesizes speech audio from text using Piper TTS (with local fallback).

- **Request Body (`AuraSpeakRequest`)**:
  ```json
  {
    "text": "Namaste Demo User ji, your Telmisartan medicine is scheduled for 1 PM.",
    "language": "en_US"
  }
  ```
- **Response**:
  - **Content-Type**: `audio/wav`
  - **Body**: Binary WAV audio stream playable directly in browser `<audio>` elements.

---

## 3. Error Handling Reference

| HTTP Code | Error Key / Detail | Remediation |
|:---:|:---|:---|
| `400` | `Action already confirmed` | Action has already been committed; UI should lock buttons. |
| `400` | `Action expired` | 15-minute confirmation TTL elapsed; elder must re-request. |
| `401` | `Invalid authentication credentials` | Re-authenticate using `/api/v1/auth/login`. |
| `403` | `Access denied to confirm action` | Attempt to access another user's records. Blocked by multi-tenant security. |
| `404` | `Conversation not found` | The session was deleted or belongs to another account. |
| `422` | `Message content cannot be empty` | Submit non-empty text string. |
| `502` | `Groq LLM communication error` | Transient network error reaching Groq API. |
| `503` | `LLM_NOT_CONFIGURED` | Live LLM requested without configuring Groq credentials in `.env`. Deterministic mode active. |

