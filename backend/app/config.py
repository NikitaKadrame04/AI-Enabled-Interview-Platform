from functools import lru_cache
from pathlib import Path

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent
ENV_FILE = BACKEND_DIR / ".env"

# Only for development. Production refuses to start with this value.
DEFAULT_SECRET_KEY = "dev-only-secret-change-me-before-deploying-0123456789"


class Settings(BaseSettings):
    """Application settings, read from environment variables or backend/.env."""

    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8",
        extra="ignore",  # ignore variables that later issues will declare
    )

    app_name: str = "AI Interview Platform API"
    environment: str = "development"  # "development" or "production"
    frontend_origin: str = "http://localhost:5173"
    database_url: str = f"sqlite:///{(BACKEND_DIR / 'app.db').as_posix()}"

    # Authentication
    secret_key: str = DEFAULT_SECRET_KEY
    access_token_expire_minutes: int = 720  # 12 hours

    # Failed-login limiter: after this many failures within the window,
    # that email is blocked for the lock period.
    login_max_attempts: int = 5
    login_window_minutes: int = 10
    login_lock_minutes: int = 10
    
    # Uploads
    upload_dir: Path = BACKEND_DIR / "uploads"
    max_resume_mb: int = 5
    max_resumes_per_user: int = 5
    
    # Job descriptions and matching
    max_job_descriptions_per_user: int = 10
    use_embeddings: bool = True
    
    # LLM (any OpenAI-compatible provider; the defaults are for Groq's free tier)
    llm_api_key: str = ""
    llm_base_url: str = "https://api.groq.com/openai/v1"
    llm_model: str = "llama-3.3-70b-versatile"
    llm_timeout_seconds: int = 30
    llm_max_retries: int = 2
    
    # Interviews
    max_interviews_per_hour: int = 10

    @model_validator(mode="after")
    def check_production_secret(self):
        if self.environment == "production" and (
            self.secret_key == DEFAULT_SECRET_KEY or len(self.secret_key) < 32
        ):
            raise ValueError(
                "SECRET_KEY must be a random value of at least 32 characters when ENVIRONMENT=production"
            )
        return self


@lru_cache
def get_settings() -> Settings:
    """Create the settings once and reuse them everywhere."""
    return Settings()