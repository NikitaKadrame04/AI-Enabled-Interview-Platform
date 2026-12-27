from app.models import User
from app.services import llm
from tests.helpers import SAMPLE_LINES, make_pdf
from tests.test_jobs_api import JOB_TEXT

VALID = {"interview_type": "mixed", "consent": True}


def create(client, headers, **overrides):
    return client.post("/interviews", json={**VALID, **overrides}, headers=headers)


def upload_resume(client, headers):
    return client.post(
        "/resume/upload",
        files={"file": ("resume.pdf", make_pdf(SAMPLE_LINES), "application/pdf")},
        headers=headers,
    ).json()["id"]


def create_job(client, headers):
    return client.post("/jobs", json={"title": "Data Analyst", "text": JOB_TEXT}, headers=headers).json()["id"]


def test_interviews_require_login(client):
    assert client.post("/interviews", json=VALID).status_code == 401
    assert client.get("/interviews").status_code == 401
    assert client.get("/interviews/1").status_code == 401


def test_create_with_defaults_uses_the_bank_when_no_model_is_configured(client, make_headers):
    response = create(client, make_headers())
    assert response.status_code == 201
    body = response.json()
    assert body["interview_type"] == "mixed"
    assert body["experience_level"] == "fresher"
    assert body["difficulty"] == "easy"  # "auto" for a fresher
    assert body["num_questions"] == 5 and body["seconds_per_answer"] == 120
    assert body["question_source"] == "bank" and body["status"] == "ready"
    assert body["consent_at"] and body["resume_id"] is None and body["job_id"] is None

    questions = body["questions"]
    assert [q["position"] for q in questions] == [1, 2, 3, 4, 5]
    assert [q["question_type"] for q in questions] == ["technical", "hr", "behavioral", "situational", "technical"]
    assert [q["difficulty"] for q in questions] == ["easy", "easy", "easy", "easy", "medium"]
    assert len({q["text"] for q in questions}) == 5
    assert {q["source"] for q in questions} == {"bank"}


def test_consent_is_required(client, make_headers):
    headers = make_headers()
    assert create(client, headers, consent=False).status_code == 422
    assert client.post("/interviews", json={"interview_type": "mixed"}, headers=headers).status_code == 422
    assert client.get("/interviews", headers=headers).json() == []  # nothing was prepared


def test_settings_are_validated(client, make_headers):
    headers = make_headers()
    for bad in [
        {"interview_type": "cooking"},
        {"num_questions": 2},
        {"num_questions": 11},
        {"seconds_per_answer": 10},
        {"seconds_per_answer": 301},
        {"difficulty": "impossible"},
        {"experience_level": "guru"},
        {"target_role": "x" * 101},
    ]:
        assert create(client, headers, **bad).status_code == 422, bad
    ok = create(client, headers, difficulty="hard", num_questions=3, seconds_per_answer=60, target_role="  Data   Analyst ")
    assert ok.status_code == 201
    assert ok.json()["target_role"] == "Data Analyst"
    assert [q["difficulty"] for q in ok.json()["questions"]] == ["medium", "hard", "hard"]


def test_profile_supplies_level_and_role(client, make_headers, db_session):
    headers = make_headers()
    profile = db_session.query(User).one().profile  # created at registration, with empty fields
    profile.target_role = "Backend Developer"
    profile.experience_level = "senior"
    db_session.commit()

    body = create(client, headers).json()
    assert body["experience_level"] == "senior"
    assert body["difficulty"] == "hard"
    assert body["target_role"] == "Backend Developer"

    override = create(client, headers, experience_level="junior", target_role="QA Engineer").json()
    assert override["experience_level"] == "junior" and override["difficulty"] == "medium"
    assert override["target_role"] == "QA Engineer"


def test_resume_and_job_shape_the_technical_questions(client, make_headers):
    headers = make_headers()
    resume_id, job_id = upload_resume(client, headers), create_job(client, headers)
    body = create(client, headers, interview_type="technical", resume_id=resume_id, job_id=job_id).json()
    assert body["resume_id"] == resume_id and body["job_id"] == job_id
    assert body["target_role"] == "Data Analyst"  # taken from the job title
    skills = [q["skill"] for q in body["questions"]]
    assert all(skill in {"sql", "python", "pandas", "aws", "docker"} for skill in skills)


def test_resume_and_job_must_belong_to_the_user(client, make_headers):
    owner = make_headers("a@example.com", "Asha Rao")
    other = make_headers("b@example.com", "Bela Shah")
    resume_id, job_id = upload_resume(client, owner), create_job(client, owner)
    assert create(client, other, resume_id=resume_id).status_code == 404
    assert create(client, other, job_id=job_id).status_code == 404
    assert create(client, owner, resume_id=999).status_code == 404


def test_a_model_written_interview(client, make_headers, monkeypatch):
    texts = [f"Walk me through an example number {n} from your own experience." for n in range(5)]
    monkeypatch.setattr(llm, "is_configured", lambda: True)
    monkeypatch.setattr(llm, "complete_json", lambda messages, **kwargs: {"questions": texts})
    body = create(client, make_headers()).json()
    assert body["question_source"] == "llm"
    assert [q["text"] for q in body["questions"]] == texts


def test_model_failure_still_gives_an_interview(client, make_headers, monkeypatch):
    def failing(messages, **kwargs):
        raise llm.LLMError("unavailable")

    monkeypatch.setattr(llm, "is_configured", lambda: True)
    monkeypatch.setattr(llm, "complete_json", failing)
    response = create(client, make_headers())
    assert response.status_code == 201
    assert response.json()["question_source"] == "bank"


def test_list_and_get_are_private_to_the_owner(client, make_headers):
    owner = make_headers("a@example.com", "Asha Rao")
    other = make_headers("b@example.com", "Bela Shah")
    first = create(client, owner, interview_type="hr").json()
    second = create(client, owner, interview_type="technical").json()

    listing = client.get("/interviews", headers=owner).json()
    assert [item["id"] for item in listing] == [second["id"], first["id"]]  # newest first
    assert "questions" not in listing[0]

    detail = client.get(f"/interviews/{first['id']}", headers=owner).json()
    assert detail["questions"] == first["questions"]
    assert client.get(f"/interviews/{first['id']}", headers=other).status_code == 404
    assert client.get("/interviews", headers=other).json() == []
    assert client.get("/interviews/999", headers=owner).status_code == 404


def test_interviews_per_hour_are_limited(client, make_headers):
    headers = make_headers()
    for _ in range(10):
        assert create(client, headers, num_questions=3).status_code == 201
    response = create(client, headers, num_questions=3)
    assert response.status_code == 429
    assert "10 interviews per hour" in response.json()["detail"]
    other = make_headers("b@example.com", "Bela Shah")
    assert create(client, other, num_questions=3).status_code == 201  # the limit is per user


def test_deleting_the_resume_keeps_the_interview(client, make_headers):
    headers = make_headers()
    resume_id = upload_resume(client, headers)
    interview_id = create(client, headers, resume_id=resume_id).json()["id"]
    assert client.delete(f"/resume/{resume_id}", headers=headers).status_code == 204
    kept = client.get(f"/interviews/{interview_id}", headers=headers).json()
    assert kept["resume_id"] is None
    assert len(kept["questions"]) == 5