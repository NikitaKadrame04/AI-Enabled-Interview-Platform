
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings


settings = get_settings()


app = FastAPI(
    title=settings.app_name,
    description="Backend for the AI-Enabled Interview Performance and Soft Skills Evaluation Platform.",
    version="0.1.0",
)


# Allow the frontend to communicate with the backend.
allowed_origins = [
    settings.frontend_origin,
    settings.frontend_origin.replace("localhost", "127.0.0.1"),
]


app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", tags=["system"])
def health_check():
    """Confirms that the backend is running."""
    return {"status": "ok"}
