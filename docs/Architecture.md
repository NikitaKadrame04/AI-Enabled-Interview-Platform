# Architecture
Components

| Part | Technology | Responsibility |
|------|-----------|----------------|
| Frontend | React, Vite, Tailwind, React Router, Recharts | Screens, interview room, recording, reports |
| Backend API | FastAPI, SQLAlchemy | Authentication, data, analysis pipeline, scoring |
| Database | SQLite | Users, resumes, interviews, answers, reports |
| Speech | FFmpeg, faster-whisper | Audio extraction and transcription |
| Vision | OpenCV, MediaPipe | Frame sampling and face landmarks |
| NLP / LLM | sentence-transformers, free-tier LLM through one wrapper | Question generation, answer evaluation, feedback |


## Input rule
Answers are given only as video recordings with audio. There is no text-answer mode.
The browser's live captions are used only to help the AI decide on a follow-up question
during the interview. They are not stored as the transcript. The final transcript always
comes from faster-whisper.


## Data flow
1. The candidate registers, uploads a resume and optionally a job description.
2. The backend extracts skills and calculates a resume-JD match.
3. The backend generates interview questions (LLM, with a fallback question bank).
4. In the interview room the AI asks each question aloud and the browser records the answer.
5. Each recording is uploaded to the backend.
6. The backend extracts the audio with FFmpeg and transcribes it with faster-whisper.
7. Speech metrics, content metrics and video metrics are computed.
8. Metrics are combined into a weighted confidence score with an explanation per component.
9. The report, history and progress dashboard are shown to the candidate.
10. Video files are deleted after analysis. Users can delete all their data.


## Folder layout (grows as issues are completed)
- backend/app: application code (config, main, and later models, routers, services)
- backend/tests: automated tests



backend/uploads: stored recordings and resumes (never committed)

frontend/src: pages, components, api client

docs: project documents


## Database (SQLite through SQLAlchemy)

Tables are created automatically when the backend starts. Later issues add more tables.

| Table | Columns | Notes |
|-------|---------|-------|
| users | id, full_name, email (unique), password_hash, created_at | login data only; the password is stored as a hash |
| profiles | id, user_id (unique, foreign key to users), target_role, experience_level, preferred_interview_type, updated_at | one profile per user; deleted together with the user |

Allowed values: experience_level is fresher, junior, mid or senior. preferred_interview_type is technical, hr, behavioral, situational or mixed.

During development, if a column is added or renamed, delete `backend/app.db` and restart the backend

## Authentication

Passwords are stored only as bcrypt hashes. After login the backend returns a signed JWT access token
(12 hours). The frontend sends it as `Authorization: Bearer <token>` on every private request.
Private endpoints use the `get_current_user` dependency in `backend/app/security.py`.

| Method | Path | Purpose |
|--------|------|---------|
| POST | /auth/register | Create an account (409 if the email exists) |
| POST | /auth/login | Return an access token (429 after 5 failed attempts in 10 minutes) |
| GET | /auth/me | Return the logged-in user |

Rules: email is stored in lower case; password is 8 to 72 bytes with at least one letter and one digit;
wrong email and wrong password give the same error message.