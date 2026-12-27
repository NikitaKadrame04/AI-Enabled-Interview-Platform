from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import models  # noqa: F401  (importing registers the tables with Base)
from app.config import get_settings
from app.database import Base, engine
from app.routers import auth, interviews, jobs, profile, resume
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Runs once when the server starts: create any table that does not exist yet.
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title=settings.app_name,
    description="Backend for the AI-Enabled Interview Performance and Soft Skills Evaluation Platform.",
    version="0.1.0",
    lifespan=lifespan,
)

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

app.include_router(auth.router)
app.include_router(profile.router)
app.include_router(resume.router)
app.include_router(jobs.router)
app.include_router(interviews.router)


@app.get("/health", tags=["system"])
def health_check():
    """Confirms that the backend is running."""
    return {"status": "ok"}