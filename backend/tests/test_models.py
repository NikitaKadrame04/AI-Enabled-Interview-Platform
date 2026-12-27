import pytest
from sqlalchemy import inspect
from sqlalchemy.exc import IntegrityError

from app import models


def make_user(email="asha@example.com"):
    return models.User(full_name="Asha Rao", email=email, password_hash="not-a-real-hash")


def test_tables_are_created(db_engine):
    assert sorted(inspect(db_engine).get_table_names()) == [
        "interview_questions", "interview_sessions", "job_descriptions", "profiles", "resumes", "users",
    ]


def test_create_user_with_profile(db_session):
    user = make_user()
    user.profile = models.Profile(
        target_role="Data Analyst",
        experience_level="fresher",
        preferred_interview_type="technical",
    )
    db_session.add(user)
    db_session.commit()

    saved = db_session.query(models.User).filter_by(email="asha@example.com").one()
    assert saved.id is not None
    assert saved.created_at is not None
    assert saved.profile.target_role == "Data Analyst"
    assert saved.profile.experience_level in models.EXPERIENCE_LEVELS
    assert saved.profile.preferred_interview_type in models.INTERVIEW_TYPES


def test_profile_fields_are_optional(db_session):
    user = make_user()
    user.profile = models.Profile()
    db_session.add(user)
    db_session.commit()

    assert user.profile.target_role is None
    assert user.profile.experience_level is None


def test_email_must_be_unique(db_session):
    db_session.add(make_user("same@example.com"))
    db_session.commit()

    db_session.add(make_user("same@example.com"))
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_a_user_can_have_only_one_profile(db_session):
    user = make_user()
    user.profile = models.Profile(target_role="Tester")
    db_session.add(user)
    db_session.commit()

    db_session.add(models.Profile(user_id=user.id, target_role="Second"))
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_deleting_user_deletes_profile(db_session):
    user = make_user()
    user.profile = models.Profile(target_role="Tester")
    db_session.add(user)
    db_session.commit()

    db_session.delete(user)
    db_session.commit()

    assert db_session.query(models.Profile).count() == 0