from app.services.similarity import semantic_similarity

SKILL_WEIGHT = 0.6
SEMANTIC_WEIGHT = 0.4
MAX_TOPICS = 8


def label_for(score: int) -> str:
    if score >= 75:
        return "Strong match"
    if score >= 55:
        return "Good match"
    if score >= 35:
        return "Partial match"
    return "Low match"


def compare(
    resume_text: str,
    resume_skills: list[str],
    resume_years: int | None,
    job_text: str,
    job_skills: list[str],
    job_years: int | None,
) -> dict:
    """Compare a resume with a job description. Score = 60% skill coverage + 40% text similarity."""
    resume_set = set(resume_skills)
    job_set = set(job_skills)
    matched = [skill for skill in job_skills if skill in resume_set]  # job order = importance order
    missing = [skill for skill in job_skills if skill not in resume_set]
    extra = [skill for skill in resume_skills if skill not in job_set]

    similarity, method = semantic_similarity(resume_text, job_text)
    notes: list[str] = []

    if job_skills:
        coverage = len(matched) / len(job_skills)
        score = SKILL_WEIGHT * coverage + SEMANTIC_WEIGHT * similarity
    else:
        coverage = None
        score = similarity  # nothing to count, so the weights are renormalised to similarity only
        notes.append(
            "No known skills were found in this job description, so the score is based on text similarity only."
        )

    gap = None
    if job_years is not None and resume_years is not None:
        gap = max(0, job_years - resume_years)
        if gap:
            notes.append(f"The job asks for {job_years} years of experience; your resume states {resume_years}.")
    elif job_years is not None:
        notes.append(f"The job asks for {job_years} years of experience, but your resume states none.")

    match_score = round(score * 100)
    return {
        "match_score": match_score,
        "label": label_for(match_score),
        "skill_coverage": None if coverage is None else round(coverage, 3),
        "semantic_similarity": round(similarity, 3),
        "similarity_method": method,
        "matched_skills": matched,
        "missing_skills": missing,
        "extra_skills": extra,
        "suggested_topics": missing[:MAX_TOPICS],
        "resume_experience_years": resume_years,
        "required_experience_years": job_years,
        "experience_gap_years": gap,
        "notes": notes,
    }