from app.services import matcher


def patch_similarity(monkeypatch, value, method="tfidf"):
    monkeypatch.setattr(matcher, "semantic_similarity", lambda a, b: (value, method))


def run(resume_skills, job_skills, resume_years=None, job_years=None):
    return matcher.compare("resume text", resume_skills, resume_years, "job text", job_skills, job_years)


def test_score_is_60_percent_coverage_plus_40_percent_similarity(monkeypatch):
    patch_similarity(monkeypatch, 0.5)
    result = run(["python", "sql", "docker"], ["python", "sql", "aws", "react"])
    # coverage 2/4 = 0.5 -> 0.6*0.5 + 0.4*0.5 = 0.5
    assert result["match_score"] == 50
    assert result["skill_coverage"] == 0.5
    assert result["label"] == "Partial match"


def test_skill_lists_keep_job_order(monkeypatch):
    patch_similarity(monkeypatch, 0.0)
    result = run(["docker", "python", "sql"], ["react", "python", "aws", "sql"])
    assert result["matched_skills"] == ["python", "sql"]
    assert result["missing_skills"] == ["react", "aws"]  # order the job mentioned them
    assert result["extra_skills"] == ["docker"]
    assert result["suggested_topics"] == ["react", "aws"]


def test_suggested_topics_are_capped_at_eight(monkeypatch):
    patch_similarity(monkeypatch, 0.0)
    job_skills = [f"skill{n}" for n in range(12)]
    result = run([], job_skills)
    assert len(result["missing_skills"]) == 12
    assert result["suggested_topics"] == job_skills[:8]


def test_perfect_and_empty_matches(monkeypatch):
    patch_similarity(monkeypatch, 1.0)
    assert run(["python"], ["python"])["match_score"] == 100
    assert run(["python"], ["python"])["label"] == "Strong match"
    patch_similarity(monkeypatch, 0.0)
    result = run(["python"], ["java"])
    assert result["match_score"] == 0
    assert result["label"] == "Low match"


def test_job_without_known_skills_uses_similarity_only(monkeypatch):
    patch_similarity(monkeypatch, 0.8)
    result = run(["python"], [])
    assert result["skill_coverage"] is None
    assert result["match_score"] == 80
    assert any("text similarity only" in note for note in result["notes"])


def test_experience_gap(monkeypatch):
    patch_similarity(monkeypatch, 0.5)
    short = run(["python"], ["python"], resume_years=1, job_years=3)
    assert short["experience_gap_years"] == 2
    assert any("3 years" in note for note in short["notes"])
    enough = run(["python"], ["python"], resume_years=5, job_years=3)
    assert enough["experience_gap_years"] == 0
    assert enough["notes"] == []
    unknown = run(["python"], ["python"], resume_years=None, job_years=3)
    assert unknown["experience_gap_years"] is None
    assert any("states none" in note for note in unknown["notes"])
    assert run(["python"], ["python"], resume_years=2, job_years=None)["experience_gap_years"] is None


def test_labels():
    assert matcher.label_for(75) == "Strong match"
    assert matcher.label_for(74) == "Good match"
    assert matcher.label_for(55) == "Good match"
    assert matcher.label_for(54) == "Partial match"
    assert matcher.label_for(35) == "Partial match"
    assert matcher.label_for(34) == "Low match"