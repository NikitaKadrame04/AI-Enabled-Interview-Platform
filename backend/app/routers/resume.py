import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, Response, UploadFile, status
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models import Resume, User
from app.schemas import ResumeDetail, ResumeSummary
from app.security import get_current_user
from app.services.resume_parser import UnreadableResumeError, extract_text
from app.services.skill_extractor import (
    detect_sections,
    extract_experience_years,
    extract_skills,
)

router = APIRouter(prefix="/resume", tags=["resume"])
settings = get_settings()

# The first bytes of a real file of each type. Checking them stops a renamed .exe from being accepted.
SIGNATURES = {".pdf": b"%PDF-", ".docx": b"PK\x03\x04"}
PREVIEW_CHARS = 300
READ_CHUNK = 1024 * 1024


def resume_folder() -> Path:
    folder = settings.upload_dir / "resumes"
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def read_limited(upload: UploadFile, max_bytes: int) -> bytes:
    """Read the upload in chunks and stop as soon as it exceeds the size limit."""
    data = bytearray()
    while chunk := upload.file.read(READ_CHUNK):
        data.extend(chunk)
        if len(data) > max_bytes:
            raise HTTPException(413, f"The file is larger than {settings.max_resume_mb} MB")
    return bytes(data)


def get_own_resume(db: Session, user: User, resume_id: int) -> Resume:
    """Another user's resume is reported as 'not found', never as 'forbidden'."""
    resume = db.query(Resume).filter(Resume.id == resume_id, Resume.user_id == user.id).first()
    if resume is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Resume not found")
    return resume


def to_summary(resume: Resume) -> ResumeSummary:
    return ResumeSummary(
        id=resume.id,
        original_name=resume.original_name,
        experience_years=resume.experience_years,
        skill_count=len(resume.skills),
        created_at=resume.created_at,
    )


def to_detail(resume: Resume) -> ResumeDetail:
    return ResumeDetail(
        id=resume.id,
        original_name=resume.original_name,
        experience_years=resume.experience_years,
        skills=resume.skills,
        sections=resume.sections,
        text_length=len(resume.raw_text),
        text_preview=resume.raw_text[:PREVIEW_CHARS],
        created_at=resume.created_at,
    )


@router.post("/upload", response_model=ResumeDetail, status_code=status.HTTP_201_CREATED)
def upload_resume(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    original_name = Path(file.filename or "").name[:255] or "resume"
    extension = Path(original_name).suffix.lower()
    if extension not in SIGNATURES:
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, "Only PDF and DOCX files are accepted")

    count = db.query(Resume).filter(Resume.user_id == current_user.id).count()
    if count >= settings.max_resumes_per_user:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            f"You can keep up to {settings.max_resumes_per_user} resumes. Delete one to upload another.",
        )

    data = read_limited(file, settings.max_resume_mb * 1024 * 1024)
    if not data:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "The file is empty")
    if not data.startswith(SIGNATURES[extension]):
        raise HTTPException(
            status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            f"The file content does not match a real {extension[1:].upper()} file",
        )

    # The name on disk is random. The name the user chose is stored only for display.
    stored_name = f"{uuid.uuid4().hex}{extension}"
    path = resume_folder() / stored_name
    path.write_bytes(data)

    try:
        text = extract_text(path)
    except UnreadableResumeError as error:
        path.unlink(missing_ok=True)
        raise HTTPException(422, str(error)) from None

    resume = Resume(
        user_id=current_user.id,
        original_name=original_name,
        stored_name=stored_name,
        raw_text=text,
        skills=extract_skills(text),
        sections=detect_sections(text),
        experience_years=extract_experience_years(text),
    )
    db.add(resume)
    try:
        db.commit()
    except Exception:
        db.rollback()
        path.unlink(missing_ok=True)  # do not leave a file that has no database row
        raise
    db.refresh(resume)
    return to_detail(resume)


@router.get("", response_model=list[ResumeSummary])
def list_resumes(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    resumes = (
        db.query(Resume)
        .filter(Resume.user_id == current_user.id)
        .order_by(Resume.created_at.desc(), Resume.id.desc())
        .all()
    )
    return [to_summary(resume) for resume in resumes]


@router.get("/{resume_id}", response_model=ResumeDetail)
def get_resume(
    resume_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return to_detail(get_own_resume(db, current_user, resume_id))


@router.delete("/{resume_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_resume(
    resume_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    resume = get_own_resume(db, current_user, resume_id)
    path = resume_folder() / resume.stored_name
    db.delete(resume)
    db.commit()
    path.unlink(missing_ok=True)
    return Response(status_code=status.HTTP_204_NO_CONTENT)