from app import models
from app.security import create_access_token, verify_password

GOOD = {"full_name": "Asha Rao", "email": "asha@example.com", "password": "Password1"}


def register(client, **overrides):
    return client.post("/auth/register", json={**GOOD, **overrides})


def login(client, email="asha@example.com", password="Password1"):
    return client.post("/auth/login", json={"email": email, "password": password})


def auth_header(client):
    register(client)
    token = login(client).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_register_success(client):
    response = register(client)
    assert response.status_code == 201
    body = response.json()
    assert body["email"] == "asha@example.com"
    assert body["full_name"] == "Asha Rao"
    assert "password" not in body and "password_hash" not in body


def test_register_creates_empty_profile(client, db_session):
    register(client)
    user = db_session.query(models.User).one()
    assert user.profile is not None
    assert user.profile.target_role is None


def test_register_lowercases_email(client):
    assert register(client, email="Asha@Example.COM").json()["email"] == "asha@example.com"


def test_register_duplicate_email_returns_409(client):
    assert register(client).status_code == 201
    assert register(client).status_code == 409
    assert register(client, email="ASHA@example.com").status_code == 409


def test_register_rejects_weak_passwords(client):
    for weak in ["short1", "password", "12345678", "a" * 73 + "1"]:
        assert register(client, password=weak).status_code == 422


def test_register_rejects_bad_email_and_name(client):
    assert register(client, email="not-an-email").status_code == 422
    assert register(client, full_name="A").status_code == 422


def test_password_is_stored_as_hash(client, db_session):
    register(client)
    user = db_session.query(models.User).one()
    assert user.password_hash != "Password1"
    assert verify_password("Password1", user.password_hash)


def test_login_success_returns_token(client):
    register(client)
    response = login(client)
    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"
    assert response.json()["access_token"]


def test_login_failures_are_indistinguishable(client):
    register(client)
    wrong_password = login(client, password="Wrong123")
    unknown_email = login(client, email="nobody@example.com")
    assert wrong_password.status_code == 401
    assert unknown_email.status_code == 401
    assert wrong_password.json() == unknown_email.json()


def test_me_with_valid_token(client):
    response = client.get("/auth/me", headers=auth_header(client))
    assert response.status_code == 200
    assert response.json()["email"] == "asha@example.com"


def test_me_without_token_returns_401(client):
    assert client.get("/auth/me").status_code == 401


def test_me_with_bad_token_returns_401(client):
    response = client.get("/auth/me", headers={"Authorization": "Bearer abc"})
    assert response.status_code == 401


def test_me_with_token_of_deleted_user_returns_401(client, db_session):
    headers = auth_header(client)
    db_session.delete(db_session.query(models.User).one())
    db_session.commit()
    assert client.get("/auth/me", headers=headers).status_code == 401


def test_login_is_blocked_after_five_failures(client):
    register(client)
    for _ in range(5):
        assert login(client, password="Wrong123").status_code == 401
    assert login(client, password="Wrong123").status_code == 429
    assert login(client).status_code == 429  # even the right password is blocked while locked


def test_successful_login_resets_the_failure_count(client):
    register(client)
    for _ in range(4):
        assert login(client, password="Wrong123").status_code == 401
    assert login(client).status_code == 200
    for _ in range(4):
        assert login(client, password="Wrong123").status_code == 401