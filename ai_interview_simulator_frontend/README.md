# AI Interview Simulator Frontend

This README documents the current frontend implementation and the changes made after the previous dashboard/API update.
It is written to help students understand both the UI flow and how the frontend talks to the backend.

## 1) What Changed Since the Last README Update

The frontend interview flow has changed significantly.

1. The dashboard no longer uses one-shot interview completion.
2. The API flow is now multi-question:
   - Start an assessment and receive a question list.
   - Submit each answer one-by-one.
   - Request final result after all answers are submitted.
3. Voice capture now streams audio to backend transcription over WebSocket.
4. The dashboard now displays:
   - Question progress (`X of N`)
   - Live transcript
   - Final result with score, feedback, strength, and improvement

## 2) Purpose and Scope

The frontend currently provides:

1. A public landing page with CTA sections.
2. Sign in and sign up modals.
3. Protected dashboard access based on auth state.
4. Session verification against backend using `GET /auth/me`.
5. Full interview loop from topic selection to final AI evaluation.

## 3) Technology Stack

1. React 19
2. React DOM 19
3. React Router DOM 7
4. Vite 8
5. ESLint 9

## 4) Current Frontend Flow (High Level)

The dashboard works in three steps:

1. Setup step
   - User picks one topic.
   - Frontend calls `POST /interviews/start`.
   - Backend returns `attempt_id` and `questions[]`.

2. Interview step
   - UI shows one question at a time.
   - Browser records microphone input.
   - Audio chunks are streamed to WebSocket transcription endpoint.
   - User submits transcript for current question to `POST /interviews/{attempt_id}/answer`.
   - UI advances to next question.

3. Result step
   - After last answer, frontend calls `GET /interviews/{attempt_id}/result`.
   - UI renders score, feedback, strength, improvement, topic, completion time.

## 5) Current Project Structure

```text
ai_interview_simulator_frontend/
├── eslint.config.js
├── index.html
├── package.json
├── README.md
├── vite.config.js
├── public/
└── src/
    ├── App.css
    ├── App.jsx
    ├── index.css
    ├── main.jsx
    ├── assets/
    └── components/
        ├── dashboard/
        │   ├── AssessmentResultPanel.css
        │   ├── AssessmentResultPanel.jsx
        │   ├── Dashboard.css
        │   ├── Dashboard.jsx
        │   ├── InterviewSetupPanel.css
        │   ├── InterviewSetupPanel.jsx
        │   ├── VoiceInterviewPanel.css
        │   ├── VoiceInterviewPanel.jsx
        │   └── dashboardApi.js
        ├── signin/
        │   ├── SignIn.css
        │   └── SignIn.jsx
        └── signup/
            ├── SignUp.css
            └── SignUp.jsx
```

## 6) Routing and Auth Model

Routes in `App.jsx`:

1. `/`
   - Public landing page.
   - Opens sign in/sign up modals.

2. `/dashboard`
   - Guarded by `isAuthenticated` state.
   - Redirects to `/` when unauthenticated.
   - Dashboard still verifies token with backend on mount.

3. `*`
   - Catch-all redirect to `/`.

Auth storage:

1. `isAuthenticated`
2. `userEmail`
3. `accessToken`

On logout, all auth keys are removed.

## 7) Dashboard State Model (Updated)

`Dashboard.jsx` now tracks interview progression explicitly:

1. `activeStep: 'setup' | 'interview' | 'result'`
2. `topic: string`
3. `attemptId: string`
4. `questions: string[]`
5. `currentQuestionIndex: number`
6. `resultData: object | null`
7. `statusMessage: string`
8. `errorMessage: string`
9. `isSubmitting: boolean`
10. `isCheckingSession: boolean`

This is different from the old README, which described a single question + complete request flow.

## 8) API Integration Contract (Current)

Base URL:

```bash
VITE_API_BASE_URL=http://127.0.0.1:8000/api/v1
```

### 8.1 Authentication APIs

1. `POST /auth/signup`
   - Request body uses camelCase from frontend (`fullName`) and backend accepts alias.
   - Stores `access_token` on success.

2. `POST /auth/login`
   - Stores `access_token` on success.

3. `GET /auth/me`
   - Uses `Authorization: Bearer <token>`.
   - Dashboard uses this to verify session and hydrate display user.

### 8.2 Interview APIs (Updated)

1. `POST /interviews/start`

Frontend sends:

```json
{
  "topic": "System Design"
}
```

Frontend expects:

```json
{
  "attempt_id": "uuid",
  "questions": ["Q1", "Q2", "Q3", "Q4", "Q5"]
}
```

2. `POST /interviews/{attempt_id}/answer`

Frontend sends:

```json
{
  "question_index": 0,
  "transcript": "My spoken answer transcribed to text"
}
```

Frontend expects:

```json
{
  "message": "Answer saved",
  "attempt_id": "uuid",
  "question_index": 0
}
```

3. `GET /interviews/{attempt_id}/result`

Frontend expects:

```json
{
  "attempt_id": "uuid",
  "topic": "System Design",
  "score": 8,
  "feedback": "2-3 lines...",
  "strength": "One-line strength",
  "improvement": "One-line improvement",
  "created_at": "2026-04-18T12:34:56.000000+00:00"
}
```

Important mismatch fixed in docs:

1. Old docs referenced `POST /interviews/{attempt_id}/complete` with `audio_base64`.
2. Current frontend uses `/answer` and `/result` endpoints instead.

## 9) WebSocket Transcription (Newly Documented)

`VoiceInterviewPanel.jsx` uses WebSocket for real-time transcription.

### 9.1 URL generation

`dashboardApi.js` converts API base URL into WS URL:

1. `http` -> `ws`
2. `https` -> `wss`
3. Appends token query parameter:

```text
ws://<host>/ws/transcribe?token=<JWT>
```

### 9.2 Recording behavior

1. On mount, panel requests microphone access.
2. Creates `MediaRecorder`.
3. Sends binary chunks every 2 seconds.
4. Receives partial/final transcript messages.
5. On stop, sends `{ "event": "end" }` to finalize transcript.

### 9.3 Transcript lifecycle in UI

1. `liveTranscript` updates while speaking.
2. `finalTranscript` is used for answer submission.
3. User clicks "Submit transcript and continue" to save current question answer.

## 10) Module Contracts (Updated)

### 10.1 `src/components/dashboard/dashboardApi.js`

Provides:

1. `getCurrentUser()`
2. `startAssessment(topicsOrTopic)`
   - Accepts array or string.
   - Sends only one topic (`topic`) to backend.
3. `submitInterviewAnswer(sessionId, payload)`
4. `getInterviewResult(sessionId)`
5. `getTranscriptionWebSocketUrl()`

### 10.2 `src/components/dashboard/Dashboard.jsx`

Responsibilities:

1. Session validation on mount.
2. Setup -> Interview -> Result step orchestration.
3. Per-question answer submission and next-question progression.
4. Final evaluation fetch only after all questions are submitted.

### 10.3 `src/components/dashboard/InterviewSetupPanel.jsx`

Responsibilities:

1. Topic chip selection + custom topic input.
2. Submits a single normalized topic.

### 10.4 `src/components/dashboard/VoiceInterviewPanel.jsx`

Responsibilities:

1. Auto-starts recording/transcription.
2. Streams chunks via WebSocket.
3. Finalizes transcript and submits text (not raw audio) to parent callback.

### 10.5 `src/components/dashboard/AssessmentResultPanel.jsx`

Renders:

1. `score`
2. `feedback`
3. `topic`
4. `strength`
5. `improvement`
6. `created_at` formatted to local time

## 11) Error Paths and UX Behavior

1. Missing `VITE_API_BASE_URL`
   - API helper throws a clear config error.

2. Missing/expired token
   - API helper throws session expired message.
   - Dashboard triggers logout on failed session check.

3. Microphone unsupported
   - Voice panel shows warning message.

4. Empty transcript submit
   - Voice panel blocks submit and shows inline warning.

5. API failures during answer/result
   - Error banner shown in dashboard.
   - User can retry from current step.

## 12) Scripts

```bash
npm run dev
npm run build
npm run preview
npm run lint
```

## 13) Known Limitations

1. Frontend route guard uses local client state first, then server verification.
2. Token is stored in `localStorage` (development-friendly, not ideal for production).
3. No centralized API client for all app modules yet.
4. Voice flow depends on browser MediaRecorder + microphone permissions.

## 14) Suggested Next Improvements

1. Introduce shared API client and error normalization across modules.
2. Move auth/session to context provider for cleaner app-level state.
3. Add tests for:
   - setup -> interview -> result transitions
   - question index progression
   - ws transcript update behavior
   - auth guard and forced logout paths
4. Consider secure cookie-based auth for production.

## 15) Summary

The frontend has moved from a single-submit dashboard to a real multi-question interview experience with live transcription streaming. It now starts an assessment, records and transcribes each answer in real time, submits transcript per question, and fetches a structured final evaluation. This README now matches that runtime behavior and the current backend contract.
