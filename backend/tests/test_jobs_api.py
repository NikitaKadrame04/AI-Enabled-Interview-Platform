from tests.helpers import SAMPLE_LINES, make_pdf

JOB_TEXT = (
    "We are hiring a Data Analyst. You will build dashboards in Power BI, query data with SQL "
    "and use Python and Pandas. Knowledge of AWS and Docker is a plus. "
    "Minimum 3 years of experience. Strong communication skills."
)


def create_job(client, headers, title="Data Analyst", text=JOB_TEXT):
    return client.post("/jobs", json={"title": title, "text": text}, headers=headers)


def upload_resume(client, headers):
    return client.post(
        "/resume/upload",
        files={"file": ("resume.pdf", make_pdf(SAMPLE_LINES), "application/pdf")},
        headers=headers,
    )


def test_jobs_require_login(client):
    assert client.post("/jobs", json={"title": "x", "text": "y"}).status_code == 401
    assert client.get("/jobs").status_code == 401
    assert client.get("/jobs/1/match?resume_id=1").status_code == 401


def test_create_job_extracts_skills_in_order_and_experience(client, make_headers):
    response = create_job(client, make_headers())
    assert response.status_code == 201
    body = response.json()
    assert body["title"] == "Data Analyst"
    assert body["skills"][:4] == ["power bi", "sql", "python", "pandas"]  # order of first mention
    assert {"aws", "docker", "communication"} <= set(body["skills"])
    assert "java" not in body["skills"]
    assert body["required_experience_years"] == 3
    assert body["text"] == JOB_TEXT


def test_title_and_text_are_cleaned_and_validated(client, make_headers):
    headers = make_headers()
    response = create_job(client, headers, title="   Data    Analyst  ", text=f"  {JOB_TEXT}  \r\n")
    assert response.status_code == 201
    assert response.json()["title"] == "Data Analyst"
    assert response.json()["text"] == JOB_TEXT
    assert create_job(client, headers, title="A").status_code == 422
    assert create_job(client, headers, title="     ").status_code == 422
    assert create_job(client, headers, text="too short").status_code == 422
    assert create_job(client, headers, text=" " * 80).status_code == 422
    assert create_job(client, headers, text="word " * 3000).status_code == 422  # over 10,000 characters


def test_list_get_and_delete_own_jobs(client, make_headers):
    headers = make_headers()
    first = create_job(client, headers, title="First").json()
    second = create_job(client, headers, title="Second").json()

    listing = client.get("/jobs", headers=headers).json()
    assert [item["title"] for item in listing] == ["Second", "First"]
    assert listing[0]["skill_count"] == len(second["skills"])
    assert "text" not in listing[0]

    assert client.get(f"/jobs/{first['id']}", headers=headers).json()["title"] == "First"
    assert client.delete(f"/jobs/{first['id']}", headers=headers).status_code == 204
    assert client.get(f"/jobs/{first['id']}", headers=headers).status_code == 404


def test_other_users_cannot_see_delete_or_match_a_job(client, make_headers):
    owner = make_headers("a@example.com", "Asha Rao")
    other = make_headers("b@example.com", "Bela Shah")
    job_id = create_job(client, owner).json()["id"]
    resume_id = upload_resume(client, other).json()["id"]

    assert client.get(f"/jobs/{job_id}", headers=other).status_code == 404
    assert client.delete(f"/jobs/{job_id}", headers=other).status_code == 404
    assert client.get("/jobs", headers=other).json() == []
    assert client.get(f"/jobs/{job_id}/match?resume_id={resume_id}", headers=other).status_code == 404
    assert client.get(f"/jobs/{job_id}", headers=owner).status_code == 200


def test_a_user_can_keep_ten_jobs(client, make_headers):
    headers = make_headers()
    for number in range(10):
        assert create_job(client, headers, title=f"Job {number}").status_code == 201
    assert create_job(client, headers, title="Job 11").status_code == 409


def test_match_returns_the_full_comparison(client, make_headers):
    headers = make_headers()
    job_id = create_job(client, headers).json()["id"]
    resume_id = upload_resume(client, headers).json()["id"]

    response = client.get(f"/jobs/{job_id}/match?resume_id={resume_id}", headers=headers)
    assert response.status_code == 200
    body = response.json()
    assert body["resume_id"] == resume_id and body["job_id"] == job_id
    # the sample resume has python, sql, pandas, power bi, communication; the job also wants aws, docker
    assert {"python", "sql", "pandas", "power bi", "communication"} <= set(body["matched_skills"])
    assert body["missing_skills"] == ["aws", "docker"]
    assert body["suggested_topics"] == ["aws", "docker"]
    assert "machine learning" in body["extra_skills"]
    assert 0 <= body["match_score"] <= 100
    assert body["similarity_method"] == "tfidf"
    assert body["skill_coverage"] == round(len(body["matched_skills"]) / 7, 3)
    assert body["required_experience_years"] == 3
    assert body["resume_experience_years"] == 2
    assert body["experience_gap_years"] == 1


def test_match_with_unknown_ids_or_missing_resume_id(client, make_headers):
    headers = make_headers()
    job_id = create_job(client, headers).json()["id"]
    resume_id = upload_resume(client, headers).json()["id"]
    assert client.get(f"/jobs/{job_id}/match?resume_id=999", headers=headers).status_code == 404
    assert client.get(f"/jobs/999/match?resume_id={resume_id}", headers=headers).status_code == 404
    assert client.get(f"/jobs/{job_id}/match", headers=headers).status_code == 422