# AI Interview Simulator Backend

FastAPI backend for AI-driven interview practice.

It provides:

- JWT authentication
- Async PostgreSQL persistence
- LLM-generated interview questions
- Per-question answer submission
- LLM-based scoring and feedback
- Real-time speech transcription over WebSocket

---

## Table of Contents

1. [Overview](#overview)
2. [System Design](#system-design)
3. [Data Flow](#data-flow)
4. [Request Lifecycle](#request-lifecycle)
5. [Project Structure](#project-structure)
6. [Database and Migrations](#database-and-migrations)
7. [Configuration](#configuration)
8. [Running Locally](#running-locally)
9. [API Reference](#api-reference)
10. [WebSocket Transcription](#websocket-transcription)
11. [Scoring and Validation](#scoring-and-validation)
12. [Error Handling](#error-handling)
13. [Development Notes](#development-notes)
14. [Troubleshooting](#troubleshooting)
15. [Next Improvements](#next-improvements)

---

## Overview

This backend handles the full interview workflow:

1. A user signs up or logs in.
2. The user starts an interview by choosing a topic.
3. The system generates a fixed number of interview questions using an LLM.
4. The user submits answers one by one.
5. Once all answers are present, the system evaluates the interview.
6. The final score and feedback are stored and returned.
7. Optional speech input can be streamed through WebSocket for transcription.

This codebase is organized using layered architecture so business logic stays separate from API and infrastructure concerns.

---

## System Design

### High-level architecture

```mermaid
flowchart LR
    U[Client App\nWeb / Frontend] -->|HTTP + JWT| API[FastAPI REST API]
    U -->|WebSocket + JWT + audio| WS[Transcription WS]

    API --> S[Application Services]
    WS --> S

    S --> R[Repository Interfaces]
    S --> L[External Services\nOllama / Whisper / Security]

    R --> DB[(PostgreSQL)]
    L --> OLLAMA[Ollama Server]
    L --> WHISPER[Whisper Runtime]
```

### Layer responsibilities

```mermaid
flowchart TB
    subgraph API["API Layer"]
        A1[Routes]
        A2[Request/Response Schemas]
        A3[Auth Dependencies]
    end

    subgraph APP["Application Layer"]
        B1[AuthService]
        B2[InterviewService]
        B3[Business Rules]
    end

    subgraph DOMAIN["Domain Layer"]
        C1[Entities]
        C2[Repository Contracts]
    end

    subgraph INFRA["Infrastructure Layer"]
        D1[PostgreSQL Repositories]
        D2[Token Service]
        D3[Password Hasher]
        D4[Ollama Client]
        D5[Whisper Service]
    end

    subgraph DB["Database Layer"]
        E1[SQLAlchemy Models]
        E2[Async Session]
        E3[(PostgreSQL)]
    end

    API --> APP --> DOMAIN
    APP --> INFRA
    INFRA --> DB
    DB --> E3
```

### Why this structure exists

- API code stays thin
- Business logic is easy to test
- Database or LLM providers can be swapped later
- Repositories isolate SQLAlchemy details from services

---

## Data Flow

### What comes in

- Signup/login payloads
- Interview topic
- Answer payloads
- JWT token
- Audio chunks over WebSocket
- WebSocket control events like `ping`, `reset`, `end`

### How it is processed

1. Request is validated by Pydantic schemas.
2. Authentication dependencies verify JWT when needed.
3. Application service executes the use case.
4. Repository reads/writes are performed asynchronously.
5. Ollama is called for question generation or evaluation.
6. Model responses are validated and retried if needed.
7. Result is saved and returned.

### What leaves the system

- JWT access token
- Interview questions
- Save confirmation for answers
- Final score and feedback
- Transcript updates for live audio sessions

---

## Request Lifecycle

### 1) Signup / login

```mermaid
sequenceDiagram
    participant C as Client
    participant API as FastAPI
    participant S as AuthService
    participant R as AuthRepository
    participant DB as PostgreSQL
    participant SEC as Security

    C->>API: POST /auth/signup or /auth/login
    API->>S: validate and execute
    S->>R: find or create user
    R->>DB: read/write users table
    S->>SEC: hash password or create token
    S-->>API: user data + JWT
    API-->>C: JSON response
```

### 2) Start interview

```mermaid
sequenceDiagram
    participant C as Client
    participant API as FastAPI
    participant S as InterviewService
    participant R as InterviewRepository
    participant L as Ollama
    participant DB as PostgreSQL

    C->>API: POST /interviews/start {topic}
    API->>S: start_assessment(user_id, topic)
    S->>R: create attempt
    R->>DB: insert interview_attempts row
    S->>L: generate_questions(topic, count)
    L-->>S: question list
    S->>R: persist questions
    R->>DB: insert interview_questions
    S-->>API: attempt_id + questions
    API-->>C: JSON response
```

### 3) Submit answers and fetch result

```mermaid
sequenceDiagram
    participant C as Client
    participant API as FastAPI
    participant S as InterviewService
    participant R as InterviewRepository
    participant E as Ollama Evaluator
    participant DB as PostgreSQL

    C->>API: POST /interviews/{id}/answer
    API->>S: save_answer(...)
    S->>R: verify ownership
    S->>R: upsert answer
    R->>DB: insert/update interview_answers
    API-->>C: answer saved

    C->>API: GET /interviews/{id}/result
    API->>S: get_result(...)
    S->>R: fetch attempt, questions, answers
    alt result already exists
        S-->>API: cached result
    else compute result
        S->>E: evaluate answers
        E-->>S: score + feedback JSON
        S->>R: save result
        R->>DB: insert interview_results
        S-->>API: computed result
    end
    API-->>C: final JSON
```

---

## Project Structure

```text
app/
├── main.py
├── api/
│   ├── dependencies/
│   │   ├── auth.py
│   │   └── interview.py
│   ├── router.py
│   └── v1/endpoints/
│       ├── auth.py
│       └── interviews.py
├── application/
│   ├── exceptions.py
│   └── services/
│       ├── auth_service.py
│       └── interview_service.py
├── core/
│   └── config.py
├── db/
│   ├── session.py
│   └── models/
│       ├── user.py
│       ├── interview_attempt.py
│       ├── interview_question.py
│       ├── interview_answer.py
│       └── interview_result.py
├── domain/
│   ├── entities/
│   └── repositories/
├── infrastructure/
│   ├── llm/
│   │   └── ollama_client.py
│   ├── repositories/
│   │   ├── postgres_auth_repository.py
│   │   └── postgres_interview_repository.py
│   ├── security/
│   │   ├── password_hasher.py
│   │   └── token_service.py
│   └── transcription/
│       └── whisper_service.py
└── schemas/
    ├── auth.py
    └── interview.py

alembic/
└── versions/
```

---

## Database and Migrations

### Migration timeline

1. `be18aa0d4630`
   - Created `users`

2. `6d83b68f70b0`
   - Created `interview_attempts`

3. `9f4f6dd6c2f1`
   - Added `transcript_text` to `interview_attempts`

4. `a4c1f2e9b7d3`
   - Added `topic` and `created_at` to `interview_attempts`
   - Created `interview_questions`
   - Created `interview_answers`
   - Created `interview_results`

5. `c2f8a1d4e6b9`
   - Added `strength` and `improvement` to `interview_results`

### Main tables

#### `users`
Stores registered users.

Common fields:
- `id`
- `full_name`
- `username`
- `email`
- `password_hash`

#### `interview_attempts`
Stores the interview session metadata.

New flow fields:
- `topic`
- `created_at`

Legacy compatibility fields still exist:
- `topics`
- `question`
- `result_summary`
- `transcript_text`
- `audio_base64`
- `started_at`
- `completed_at`
- `score`

#### `interview_questions`
Stores generated questions.

Important rule:
- One row per question
- Unique on `(attempt_id, question_index)`

#### `interview_answers`
Stores submitted answers.

Important rule:
- One row per answer
- Unique on `(attempt_id, question_index)`

#### `interview_results`
Stores the final evaluation.

Fields include:
- `score`
- `feedback`
- `strength`
- `improvement`
- `created_at`

```mermaid
erDiagram
    users ||--o{ interview_attempts : owns
    interview_attempts ||--o{ interview_questions : contains
    interview_attempts ||--o{ interview_answers : receives
    interview_attempts ||--|| interview_results : produces
```

---

## Configuration

Configuration is loaded from `app/core/config.py` using environment variables.

### `.env` example

```env
# CORS
CORS_ALLOW_ORIGINS=http://localhost:5173,http://localhost:3000
CORS_ALLOW_CREDENTIALS=true

# JWT
JWT_SECRET_KEY=change-this-in-production
JWT_ALGORITHM=HS256
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=30

# Database
DATABASE_URL=postgresql+asyncpg://<user>:<password>@localhost:5432/ai_interview_simulator

# Ollama
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_QUESTION_MODEL=interview-question-generator
OLLAMA_EVALUATOR_MODEL=interview-evaluator
INTERVIEW_QUESTION_COUNT=5

# Whisper
WHISPER_MODEL_SIZE=base
WHISPER_COMPUTE_TYPE=int8

# Whisper interim decode tuning (low-latency draft)
WHISPER_INTERIM_BEAM_SIZE=1
WHISPER_INTERIM_BEST_OF=1
WHISPER_INTERIM_TEMPERATURE=0.0
WHISPER_INTERIM_CONDITION_ON_PREVIOUS_TEXT=true
WHISPER_INTERIM_VAD_FILTER=false

# Whisper final decode tuning (accuracy-focused final pass)
WHISPER_FINAL_BEAM_SIZE=5
WHISPER_FINAL_BEST_OF=5
WHISPER_FINAL_TEMPERATURE=0.0
WHISPER_FINAL_CONDITION_ON_PREVIOUS_TEXT=false
WHISPER_FINAL_VAD_FILTER=true

# WebSocket transcription cadence and post-processing
TRANSCRIPTION_MIN_BUFFER_BYTES=4096
TRANSCRIPTION_INTERIM_EVERY_N_CHUNKS=3
TRANSCRIPTION_OVERLAP_MAX_WINDOW_WORDS=24
TRANSCRIPTION_DEDUP_MAX_PHRASE_WORDS=8
TRANSCRIPTION_DEDUP_REPEAT_RUN_MIN=3
```

### Notes

- `DATABASE_URL` must point to a valid PostgreSQL instance.
- `INTERVIEW_QUESTION_COUNT` controls how many questions are generated per interview.
- If Ollama is unavailable or returns invalid output after retries, the API returns `503`.
- Whisper is needed only for transcription features.
- All transcription decode and dedupe knobs above can be tuned per environment without code changes.

---

## Running Locally

### 1) Create and activate a virtual environment

```bash
cd /home/bibek/projects/ai_interview_simulator/backend
python -m venv .venv
source .venv/bin/activate
```

### 2) Install dependencies

```bash
pip install -r requirements.txt
```

### 3) Configure environment

Create a `.env` file in `backend/`.

### 4) Run migrations

```bash
alembic upgrade head
```

### 5) Start the server

```bash
uvicorn app.main:app --reload
```

### 6) Open API docs

- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

---

## API Reference

Base path: `/api/v1`

### Auth

#### `POST /auth/signup`
Creates a user and returns a JWT.

#### `POST /auth/login`
Validates credentials and returns a JWT.

#### `GET /auth/me`
Returns the current authenticated user.

---

### Interview

#### `POST /interviews/start`
Starts an interview session for a topic.

Request:

```json
{
  "topic": "System Design"
}
```

Response:

```json
{
  "attempt_id": "uuid",
  "questions": ["Q1", "Q2", "Q3", "Q4", "Q5"]
}
```

Common errors:
- `400` invalid topic
- `401` unauthorized
- `503` model unavailable

#### `POST /interviews/{attempt_id}/answer`
Submits one answer for one question index.

Request:

```json
{
  "question_index": 0,
  "transcript": "My answer text"
}
```

Response:

```json
{
  "message": "Answer saved",
  "attempt_id": "uuid",
  "question_index": 0
}
```

Common errors:
- `400` invalid index or empty transcript
- `401` unauthorized
- `404` attempt not found or not owned by the user

#### `GET /interviews/{attempt_id}/result`
Computes or returns the final result.

Response:

```json
{
  "attempt_id": "uuid",
  "topic": "System Design",
  "score": 8,
  "feedback": "Line 1\nLine 2",
  "strength": "Clear structure and strong communication.",
  "improvement": "Add more concrete trade-off examples.",
  "created_at": "2026-04-18T12:34:56.000000+00:00"
}
```

Common errors:
- `400` missing answers or invalid state
- `401` unauthorized
- `404` attempt not found or not owned by the user
- `503` evaluator unavailable or invalid repeated LLM output

---

## WebSocket Transcription

Supported routes:

- `/ws/transcribe`
- `/api/v1/interviews/ws/transcribe`

### Connection

Pass the JWT token as a query parameter:

```text
ws://localhost:8000/ws/transcribe?token=<JWT>
```

Invalid tokens are rejected with close code `4401`.

### Client message types

#### Binary audio chunks
Send WebM audio data as binary frames.

#### Control events
Send JSON text frames such as:

```json
{"event":"ping"}
```

```json
{"event":"reset"}
```

```json
{"event":"end"}
```

Also accepted by the handler:
- `finalize`
- `stop`

### Server response types

#### Interim transcript

```json
{
  "text": "full transcript so far",
  "delta": "new part only",
  "is_final": false
}
```

Notes:
- Interim messages are low-latency draft output.
- `delta` is overlap-aware to reduce duplicate tails when the ASR revises earlier words.

#### Final transcript

```json
{
  "text": "final transcript",
  "delta": "last segment",
  "is_final": true
}
```

Notes:
- Final transcript is generated from the full aggregated recording with stricter decoding settings.
- The client should replace interim text with the final text when `is_final: true`.
- A conservative repetition cleaner is applied on the final text to collapse obvious duplicate loops.

#### Control acknowledgements / errors

```json
{"event":"pong"}
```

```json
{"event":"reset-ack"}
```

```json
{"error":"Unsupported control event"}
```

---

## Scoring and Validation

The evaluator is expected to return strict JSON:

```json
{
  "score": 0,
  "feedback": "2-3 lines",
  "strength": "1 line",
  "improvement": "1 line"
}
```

### Validation rules

- `score` must be an integer between `0` and `10`
- `feedback` must contain 2–3 non-empty lines
- `strength` must be exactly one meaningful line
- `improvement` must be exactly one meaningful line

### Retry behavior

- Invalid model output is retried up to 3 times
- If validation still fails, the API returns `503`

---

## Error Handling

Common errors and meanings:

- `400` — invalid request, incomplete interview state, or invalid input
- `401` — missing, invalid, or expired JWT
- `404` — attempt not found or does not belong to the current user
- `409` — duplicate email during signup
- `503` — external dependency failure or repeated invalid LLM output

---

## Development Notes

- Keep business rules inside services, not routes.
- Treat LLM output as untrusted input.
- Keep repository methods small and deterministic.
- Prefer upserts or idempotent writes for answer/result persistence.
- Preserve legacy `interview_attempts` fields until migration cleanup is complete.
- Use async DB sessions consistently.

---

## Troubleshooting

### `401 Unauthorized`
Possible causes:
- Missing `Authorization: Bearer <token>`
- Expired token
- Wrong `JWT_SECRET_KEY`

### `404 Assessment session not found`
Possible causes:
- Incorrect `attempt_id`
- Attempt belongs to a different user

### `400 All questions must be answered before requesting result`
Possible causes:
- One or more answers were not saved yet

### `503 Service unavailable`
Possible causes:
- Ollama is not running
- Wrong model name in `.env`
- Model output fails validation repeatedly

### WebSocket audio errors
Possible causes:
- Invalid WebM stream
- Incomplete binary chunks
- Client closed the stream too early

---

## Next Improvements

- Add refresh token support
- Add rate limiting for auth and interview endpoints
- Add automated tests for services and routes
- Add structured logging with request IDs
- Add metrics and tracing
- Remove legacy attempt fields after migration cleanup
- Add deployment notes for Docker and production setup

---

## Useful Links

- FastAPI: https://fastapi.tiangolo.com
- SQLAlchemy Async: https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html
- Alembic: https://alembic.sqlalchemy.org
- PyJWT: https://pyjwt.readthedocs.io
- faster-whisper: https://github.com/SYSTRAN/faster-whisper
- Ollama API: https://github.com/ollama/ollama/blob/main/docs/api.md

## Whisper / faster-whisper Implementation Details

The backend uses `faster-whisper` through this service:

- `app/infrastructure/transcription/whisper_service.py`

### How it is implemented

`WhisperTranscriptionService` does the following:

1. Lazily imports `faster_whisper` at runtime (`importlib.import_module('faster_whisper')`)
2. Lazily creates the model on first use:
   - `WhisperModel(self.model_size, compute_type=self.compute_type)`
3. Uses two transcription modes:
  - `transcribe_interim_bytes(...)` for low-latency streaming updates
  - `transcribe_final_bytes(...)` for higher-accuracy finalize pass
4. For each audio payload:
   - writes bytes to a temporary `.webm` file
  - calls `model.transcribe(temp_path, **decode_options)`
   - joins segment text into a single transcript
   - deletes the temporary file in `finally`

Interim mode defaults:
- `beam_size=1`
- `best_of=1`
- `temperature=0.0`
- `condition_on_previous_text=True`
- `vad_filter=False`

Final mode defaults:
- `beam_size=5`
- `best_of=5`
- `temperature=0.0`
- `condition_on_previous_text=False`
- `vad_filter=True`

These defaults can be overridden with environment variables:
- `WHISPER_INTERIM_*`
- `WHISPER_FINAL_*`

Route-level behavior in `interviews.py`:
- interim updates are sent from periodic full-buffer drafts
- final event (`end`/`finalize`/`stop`) re-transcribes the full buffer using final mode
- final text is post-processed to collapse obvious repeated phrase loops

Runtime route tuning environment variables:
- `TRANSCRIPTION_MIN_BUFFER_BYTES`
- `TRANSCRIPTION_INTERIM_EVERY_N_CHUNKS`
- `TRANSCRIPTION_OVERLAP_MAX_WINDOW_WORDS`
- `TRANSCRIPTION_DEDUP_MAX_PHRASE_WORDS`
- `TRANSCRIPTION_DEDUP_REPEAT_RUN_MIN`

So model loading is **deferred** until the first transcription request, not at app startup.

### Where model size/type come from

Configured via environment variables (see Configuration section):

- `WHISPER_MODEL_SIZE` (default in code: `base`)
- `WHISPER_COMPUTE_TYPE` (default in code: `int8`)

These values are passed directly to `WhisperModel(...)`.

### Where the model is downloaded

Because `model_size` is a name like `base` (not a local path), `faster-whisper` downloads model files automatically on first load and caches them locally.

On Linux, cache is typically under:

- `~/.cache/huggingface/hub`

Depending on environment variables, cache may move to:

- `$HF_HOME` (base Hugging Face cache directory)
- `$HUGGINGFACE_HUB_CACHE` (hub cache directory)

### Temporary audio file location

Incoming WebSocket audio chunks are written to a temp file via `tempfile.NamedTemporaryFile(...)`.

On Linux this is usually:

- `/tmp` (or `$TMPDIR` if set)

The file is removed after transcription completes (or fails).

### Failure behavior

Service raises clear runtime errors for:

- missing `faster-whisper` install
- missing dependency during import
- invalid/incomplete WebM payload decoding

Error message used for decode failures:

- `Unable to decode audio payload. Send a complete, valid WebM audio blob.`

### Operational note

First transcription request may be slower due to model download + initialization.
Subsequent requests reuse the in-process cached model (`self._model`).