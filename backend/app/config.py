from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# The backend folder is one level above this "app" folder.
BACKEND_DIR = Path(__file__).resolve().parent.parent
ENV_FILE = BACKEND_DIR / ".env"


class Settings(BaseSettings):
    """Application settings, read from environment variables or backend/.env."""

    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8",
        extra="ignore",  # ignore variables that later issues will declare
    )

    app_name: str = "AI Interview Platform API"
    environment: str = "development"
    frontend_origin: str = "http://localhost:5173"
    # Default: an absolute path to backend/app.db, so it does not matter
    # which folder you start the server from.
    database_url: str = f"sqlite:///{(BACKEND_DIR / 'app.db').as_posix()}"


@lru_cache
def get_settings() -> Settings:
    """Create the settings once and reuse them everywhere."""
    return Settings()