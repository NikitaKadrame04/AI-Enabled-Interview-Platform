from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models import JobDescription, User
from app.routers.resume import get_own_resume
from app.schemas import (
    JobDescriptionCreate,
    JobDescriptionDetail,
    JobDescriptionSummary,
    MatchResult,
)
from app.security import get_current_user
from app.services.matcher import compare
from app.services.skill_extractor import extract_experience_years, extract_skills_in_order

router = APIRouter(prefix="/jobs", tags=["jobs"])
settings = get_settings()


def get_own_job(db: Session, user: User, job_id: int) -> JobDescription:
    """Another user's job description is reported as 'not found', never as 'forbidden'."""
    job = (
        db.query(JobDescription)
        .filter(JobDescription.id == job_id, JobDescription.user_id == user.id)
        .first()
    )
    if job is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Job description not found")
    return job


def to_summary(job: JobDescription) -> JobDescriptionSummary:
    return JobDescriptionSummary(
        id=job.id,
        title=job.title,
        skill_count=len(job.skills),
        required_experience_years=job.required_experience_years,
        created_at=job.created_at,
    )


def to_detail(job: JobDescription) -> JobDescriptionDetail:
    return JobDescriptionDetail(
        id=job.id,
        title=job.title,
        text=job.raw_text,
        skills=job.skills,
        required_experience_years=job.required_experience_years,
        created_at=job.created_at,
    )


@router.post("", response_model=JobDescriptionDetail, status_code=status.HTTP_201_CREATED)
def create_job(
    body: JobDescriptionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    count = db.query(JobDescription).filter(JobDescription.user_id == current_user.id).count()
    if count >= settings.max_job_descriptions_per_user:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            f"You can keep up to {settings.max_job_descriptions_per_user} job descriptions. "
            "Delete one to add another.",
        )
    job = JobDescription(
        user_id=current_user.id,
        title=body.title,
        raw_text=body.text,
        skills=extract_skills_in_order(body.text),
        required_experience_years=extract_experience_years(body.text),
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    return to_detail(job)


@router.get("", response_model=list[JobDescriptionSummary])
def list_jobs(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    jobs = (
        db.query(JobDescription)
        .filter(JobDescription.user_id == current_user.id)
        .order_by(JobDescription.created_at.desc(), JobDescription.id.desc())
        .all()
    )
    return [to_summary(job) for job in jobs]


@router.get("/{job_id}", response_model=JobDescriptionDetail)
def get_job(
    job_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return to_detail(get_own_job(db, current_user, job_id))


@router.delete("/{job_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_job(
    job_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    db.delete(get_own_job(db, current_user, job_id))
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{job_id}/match", response_model=MatchResult)
def match_resume(
    job_id: int,
    resume_id: int = Query(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    job = get_own_job(db, current_user, job_id)
    resume = get_own_resume(db, current_user, resume_id)
    result = compare(
        resume_text=resume.raw_text,
        resume_skills=resume.skills,
        resume_years=resume.experience_years,
        job_text=job.raw_text,
        job_skills=job.skills,
        job_years=job.required_experience_years,
    )
    return MatchResult(resume_id=resume.id, job_id=job.id, **result)