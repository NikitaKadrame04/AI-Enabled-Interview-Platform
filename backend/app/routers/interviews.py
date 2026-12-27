from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models import InterviewQuestion, InterviewSession, JobDescription, User, utcnow
from app.routers.jobs import get_own_job
from app.routers.resume import get_own_resume
from app.schemas import InterviewCreate, InterviewDetail, InterviewSummary
from app.security import get_current_user
from app.services import question_generator as generator

router = APIRouter(prefix="/interviews", tags=["interviews"])
settings = get_settings()


def get_own_interview(db: Session, user: User, interview_id: int) -> InterviewSession:
    """Another user's interview is reported as 'not found', never as 'forbidden'."""
    interview = (
        db.query(InterviewSession)
        .filter(InterviewSession.id == interview_id, InterviewSession.user_id == user.id)
        .first()
    )
    if interview is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Interview not found")
    return interview


@router.post("", response_model=InterviewDetail, status_code=status.HTTP_201_CREATED)
def create_interview(
    body: InterviewCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Each interview can cost language-model requests, so the number prepared per hour is limited.
    recent = (
        db.query(InterviewSession)
        .filter(
            InterviewSession.user_id == current_user.id,
            InterviewSession.created_at >= utcnow() - timedelta(hours=1),
        )
        .count()
    )
    if recent >= settings.max_interviews_per_hour:
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS,
            f"You can prepare up to {settings.max_interviews_per_hour} interviews per hour. Please try again later.",
        )

    resume = get_own_resume(db, current_user, body.resume_id) if body.resume_id is not None else None
    job: JobDescription | None = get_own_job(db, current_user, body.job_id) if body.job_id is not None else None

    profile = current_user.profile
    experience_level = body.experience_level or (profile.experience_level if profile else None) or "fresher"
    role = body.target_role or (profile.target_role if profile else None) or (job.title if job else None)

    base = generator.base_difficulty(experience_level, body.difficulty)
    resume_skills = resume.skills if resume else []
    job_skills = job.skills if job else []
    focus_skills = generator.choose_focus_skills(resume_skills, job_skills)
    plan = generator.build_plan(body.interview_type, body.num_questions, base, focus_skills)

    questions = generator.generate_questions(
        plan,
        role=role,
        experience_level=experience_level,
        interview_type=body.interview_type,
        resume_text=resume.raw_text if resume else None,
        resume_skills=resume_skills,
        job_title=job.title if job else None,
        job_text=job.raw_text if job else None,
        job_skills=job_skills,
        focus_skills=focus_skills,
    )

    interview = InterviewSession(
        user_id=current_user.id,
        resume_id=resume.id if resume else None,
        job_id=job.id if job else None,
        interview_type=body.interview_type,
        difficulty=base,
        experience_level=experience_level,
        target_role=role[:100] if role else None,
        num_questions=len(questions),
        seconds_per_answer=body.seconds_per_answer,
        question_source=generator.source_of(questions),
        consent_at=utcnow(),
        questions=[
            InterviewQuestion(
                position=number,
                text=q["text"],
                question_type=q["type"],
                difficulty=q["difficulty"],
                skill=q["skill"],
                source=q["source"],
            )
            for number, q in enumerate(questions, start=1)
        ],
    )
    db.add(interview)
    db.commit()
    db.refresh(interview)
    return interview


@router.get("", response_model=list[InterviewSummary])
def list_interviews(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return (
        db.query(InterviewSession)
        .filter(InterviewSession.user_id == current_user.id)
        .order_by(InterviewSession.created_at.desc(), InterviewSession.id.desc())
        .all()
    )


@router.get("/{interview_id}", response_model=InterviewDetail)
def get_interview(
    interview_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return get_own_interview(db, current_user, interview_id)