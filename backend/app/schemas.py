import re
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.models import EXPERIENCE_LEVELS, INTERVIEW_TYPES


def clean_full_name(value: str) -> str:
    """Trim and collapse repeated spaces, then require at least 2 characters."""
    value = " ".join(value.split())
    if len(value) < 2:
        raise ValueError("Name must have at least 2 characters")
    return value


class RegisterIn(BaseModel):
    full_name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)

    @field_validator("full_name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        return clean_full_name(value)

    @field_validator("email")
    @classmethod
    def lowercase_email(cls, value: str) -> str:
        return value.lower()

    @field_validator("password")
    @classmethod
    def check_password_rules(cls, value: str) -> str:
        if len(value.encode("utf-8")) > 72:
            raise ValueError("Password must be at most 72 bytes")
        if not re.search(r"[A-Za-z]", value) or not re.search(r"\d", value):
            raise ValueError("Password must contain at least one letter and one digit")
        return value


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def lowercase_email(cls, value: str) -> str:
        return value.lower()


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)  # lets us return a database User directly

    id: int
    full_name: str
    email: str
    created_at: datetime
    # No password_hash here, so it can never leak in a response.


class ProfileOut(BaseModel):
    full_name: str
    email: str
    target_role: str | None
    experience_level: str | None
    preferred_interview_type: str | None


class ProfileUpdate(BaseModel):
    """PUT replaces all four fields. Optional ones can be sent as null to clear them."""

    full_name: str = Field(min_length=2, max_length=100)
    target_role: str | None = Field(default=None, max_length=100)
    experience_level: str | None = None
    preferred_interview_type: str | None = None

    @field_validator("full_name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        return clean_full_name(value)

    @field_validator("target_role")
    @classmethod
    def clean_role(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = " ".join(value.split())
        return value or None  # a blank role means "not set"

    @field_validator("experience_level")
    @classmethod
    def check_level(cls, value: str | None) -> str | None:
        if value is not None and value not in EXPERIENCE_LEVELS:
            raise ValueError(f"Experience level must be one of: {', '.join(EXPERIENCE_LEVELS)}")
        return value

    @field_validator("preferred_interview_type")
    @classmethod
    def check_type(cls, value: str | None) -> str | None:
        if value is not None and value not in INTERVIEW_TYPES:
            raise ValueError(f"Interview type must be one of: {', '.join(INTERVIEW_TYPES)}")
        return value


class ResumeSummary(BaseModel):
    id: int
    original_name: str
    experience_years: int | None
    skill_count: int
    created_at: datetime


class ResumeDetail(BaseModel):
    id: int
    original_name: str
    experience_years: int | None
    skills: list[str]
    sections: list[str]
    text_length: int
    text_preview: str  # the first 300 characters only; the full text stays on the server
    created_at: datetime


class JobDescriptionCreate(BaseModel):
    title: str = Field(min_length=2, max_length=150)
    text: str = Field(min_length=50, max_length=10000)

    @field_validator("title")
    @classmethod
    def clean_title(cls, value: str) -> str:
        value = " ".join(value.split())
        if len(value) < 2:
            raise ValueError("Title must have at least 2 characters")
        return value

    @field_validator("text")
    @classmethod
    def clean_text(cls, value: str) -> str:
        value = value.replace("\r\n", "\n").replace("\r", "\n").strip()
        if len(value) < 50:
            raise ValueError("The job description must have at least 50 characters")
        return value


class JobDescriptionSummary(BaseModel):
    id: int
    title: str
    skill_count: int
    required_experience_years: int | None
    created_at: datetime


class JobDescriptionDetail(BaseModel):
    id: int
    title: str
    text: str
    skills: list[str]
    required_experience_years: int | None
    created_at: datetime


class MatchResult(BaseModel):
    resume_id: int
    job_id: int
    match_score: int  # 0 to 100
    label: str
    skill_coverage: float | None  # share of the job's skills found on the resume; None if the job lists none
    semantic_similarity: float  # 0 to 1
    similarity_method: str  # "embeddings" or "tfidf"
    matched_skills: list[str]
    missing_skills: list[str]
    extra_skills: list[str]
    suggested_topics: list[str]
    resume_experience_years: int | None
    required_experience_years: int | None
    experience_gap_years: int | None
    notes: list[str]



class InterviewCreate(BaseModel):
    interview_type: str
    difficulty: str = "auto"
    num_questions: int = Field(default=5, ge=3, le=10)
    seconds_per_answer: int = Field(default=120, ge=30, le=300)
    resume_id: int | None = None
    job_id: int | None = None
    target_role: str | None = Field(default=None, max_length=100)
    experience_level: str | None = None
    consent: bool

    @field_validator("interview_type")
    @classmethod
    def check_type(cls, value: str) -> str:
        if value not in INTERVIEW_TYPES:
            raise ValueError(f"Interview type must be one of: {', '.join(INTERVIEW_TYPES)}")
        return value

    @field_validator("difficulty")
    @classmethod
    def check_difficulty(cls, value: str) -> str:
        if value not in ("auto", "easy", "medium", "hard"):
            raise ValueError("Difficulty must be auto, easy, medium or hard")
        return value

    @field_validator("experience_level")
    @classmethod
    def check_level(cls, value: str | None) -> str | None:
        if value is not None and value not in EXPERIENCE_LEVELS:
            raise ValueError(f"Experience level must be one of: {', '.join(EXPERIENCE_LEVELS)}")
        return value

    @field_validator("target_role")
    @classmethod
    def clean_role(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = " ".join(value.split())
        return value or None

    @field_validator("consent")
    @classmethod
    def check_consent(cls, value: bool) -> bool:
        if value is not True:
            raise ValueError("You must agree to the recording and data-use notice to start an interview")
        return value


class InterviewQuestionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    position: int
    text: str
    question_type: str
    difficulty: str
    skill: str | None
    source: str


class InterviewSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    interview_type: str
    difficulty: str
    experience_level: str
    target_role: str | None
    num_questions: int
    seconds_per_answer: int
    question_source: str
    status: str
    created_at: datetime


class InterviewDetail(InterviewSummary):
    resume_id: int | None
    job_id: int | None
    consent_at: datetime
    questions: list[InterviewQuestionOut]