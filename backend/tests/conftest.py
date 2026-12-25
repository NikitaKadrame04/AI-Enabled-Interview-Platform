import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import models  # noqa: F401  (registers the tables)
from app.database import Base, create_db_engine, get_db
from app.main import app
from app.throttle import login_throttle
from app.config import get_settings


@pytest.fixture
def db_engine():
    """A fresh temporary in-memory database for each test. app.db is never touched."""
    engine = create_db_engine("sqlite://", poolclass=StaticPool)
    Base.metadata.create_all(bind=engine)
    yield engine
    engine.dispose()


@pytest.fixture
def db_session(db_engine):
    session = sessionmaker(bind=db_engine, autoflush=False)()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def client(db_session):
    """An API test client whose database is the temporary test database."""

    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture(autouse=True)
def reset_login_throttle():
    """Failed-login counts must not leak from one test to the next."""
    login_throttle.reset_all()
    yield
    login_throttle.reset_all()


@pytest.fixture
def make_headers(client):
    """Returns a function that registers and logs in a user, and gives the Authorization header."""

    def _make(email="asha@example.com", full_name="Asha Rao"):
        client.post(
            "/auth/register",
            json={"full_name": full_name, "email": email, "password": "Password1"},
        )
        token = client.post(
            "/auth/login", json={"email": email, "password": "Password1"}
        ).json()["access_token"]
        return {"Authorization": f"Bearer {token}"}

    return _make


@pytest.fixture(autouse=True)
def isolated_upload_dir(tmp_path, monkeypatch):
    """Every test stores uploaded files in its own temporary folder, never in backend/uploads."""
    monkeypatch.setattr(get_settings(), "upload_dir", tmp_path / "uploads")


@pytest.fixture(autouse=True)
def keyword_similarity_only(monkeypatch):
    """Tests never download or load the embedding model; they use the TF-IDF method."""
    monkeypatch.setattr(get_settings(), "use_embeddings", False)


@pytest.fixture(autouse=True)
def no_real_llm(monkeypatch):
    """No test can reach the real language model, whatever is in backend/.env."""
    monkeypatch.setattr(get_settings(), "llm_api_key", "")