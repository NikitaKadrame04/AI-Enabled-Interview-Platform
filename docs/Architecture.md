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


## Profile

| Method | Path | Purpose |
|--------|------|---------|
| GET | /profile/me | Name, email, target role, experience level, preferred interview type of the logged-in user |
| PUT | /profile/me | Replace name and the three preferences (invalid levels or types return 422) |
| resumes | id, user_id (foreign key to users), original_name, stored_name, raw_text, skills, sections, experience_years, created_at | one user may keep up to 5; deleted together with the user |
| job_descriptions | id, user_id (foreign key to users), title, raw_text, skills, required_experience_years, created_at | up to 10 per user; deleted together with the user |
| interview_sessions | id, user_id, resume_id, job_id, interview_type, difficulty, experience_level, target_role, num_questions, seconds_per_answer, question_source, status, consent_at, created_at | resume_id and job_id become empty if those items are deleted; deleted together with the user |
| interview_questions | id, session_id, position, text, question_type, difficulty, skill, source | deleted together with the session |

There is no user id in the URL, so a user can only read and edit their own profile.

## Frontend authentication flow

1. Login or register calls the API, which returns a token. The token is saved in `localStorage`.
2. `src/api/client.js` adds the token to every request.
3. On page load `AuthProvider` calls `/auth/me` to restore the session.
4. If the server returns 401 for a request that carried a token, the user is logged out.
5. `ProtectedRoute` sends logged-out visitors to `/login` and returns them to the page they wanted.

## Resume processing

| Method | Path | Purpose |
|--------|------|---------|
| POST | /resume/upload | Upload a PDF or DOCX (max 5 MB); returns extracted skills, sections and years of experience |
| GET | /resume | List the user's resumes |
| GET | /resume/{id} | Details of one resume |
| DELETE | /resume/{id} | Delete the resume and its file |

Flow: the file is checked by extension, content signature and size, stored under a random name in
`backend/uploads/resumes`, converted to text (pdfplumber for PDF, python-docx for DOCX), and then analysed with
the catalogue in `backend/app/data/skills.json`. Scanned-image PDFs are rejected because OCR is out of scope.
Skill, experience and section extraction is keyword-based and approximate.

## Job descriptions and matching

| Method | Path | Purpose |
|--------|------|---------|
| POST | /jobs | Save a pasted job description; skills and required years are extracted |
| GET | /jobs | List the user's job descriptions |
| GET | /jobs/{id} | One job description with its skills |
| DELETE | /jobs/{id} | Delete it |
| GET | /jobs/{id}/match?resume_id=N | Compare a resume with the job |

Match score = 60% skill coverage (share of the job's skills found on the resume) + 40% text similarity.
Text similarity uses the `all-MiniLM-L6-v2` model, and falls back to TF-IDF keyword similarity when the
model cannot be loaded. If the job lists no known skills, the score is text similarity only. Missing skills
keep the order in which the job mentions them, and the first eight become the suggested topics for
question generation. The frontend page is `/resume-jobs`.

## Language model and fallback questions

- `backend/app/services/llm.py` is the only file that talks to an LLM provider. It uses any OpenAI-compatible
  chat endpoint (default: Groq free tier, `llama-3.3-70b-versatile`), retries rate limits and temporary
  errors twice, and raises `LLMError` with a message that never contains the API key.
- `backend/app/services/question_bank.py` and `backend/app/data/question_bank.json` hold 121 built-in
  questions (HR, behavioral, situational, technical, and 25 skills at three difficulty levels). They are
  answerable out loud and are used whenever the model is not configured or fails.
- Settings: `LLM_API_KEY`, `LLM_BASE_URL`, `LLM_MODEL` in `backend/.env`. The key is never committed.
- Manual check: `python -m scripts.check_llm` from `backend`.


## Interview setup and question generation

| Method | Path | Purpose |
|--------|------|---------|
| POST | /interviews | Prepare an interview (consent required) and generate its questions |
| GET | /interviews | List the user's prepared interviews |
| GET | /interviews/{id} | One interview with its questions |

Flow: validate settings and consent, load the optional resume and job description, resolve the experience level
and role (request, then profile, then job title), plan one slot per question (type, difficulty, skill), ask the AI
model for the question texts, validate them, and fill any slot the model could not fill from the built-in bank.
Difficulty ramps up: the first question one level easier, the last quarter one level harder than the base level
(fresher easy, junior and mid medium, senior hard, unless chosen). Only a cleaned excerpt of the resume and job
(no email addresses, phone numbers or links) is sent to the AI provider. At most 10 interviews can be prepared
per hour per user. The frontend page is `/interview-setup`.


## Interview room (frontend)

Route `/interview/:id`. Steps: device check, intro, then for each question: asking (question read aloud with
the browser voice, also shown as text), a 3-second countdown, recording (video and audio through
`MediaRecorder`, at the time chosen on the setup page, finishable after 5 seconds), and answered; then the end
screen. The steps are a state machine in `src/lib/roomFlow.js`. The camera stream is owned by the page and is
always stopped when the page is left. Each answer is recorded separately (about 1 Mbps, WebM where supported)
and starts only after the question audio has finished. In this stage recordings stay in browser memory.
Unit tests: `cd frontend && npm test`.