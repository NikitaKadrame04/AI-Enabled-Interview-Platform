from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Profile, User
from app.schemas import ProfileOut, ProfileUpdate
from app.security import get_current_user

router = APIRouter(prefix="/profile", tags=["profile"])


def build_profile_out(user: User) -> ProfileOut:
    profile = user.profile
    return ProfileOut(
        full_name=user.full_name,
        email=user.email,
        target_role=profile.target_role if profile else None,
        experience_level=profile.experience_level if profile else None,
        preferred_interview_type=profile.preferred_interview_type if profile else None,
    )


@router.get("/me", response_model=ProfileOut)
def get_my_profile(current_user: User = Depends(get_current_user)):
    return build_profile_out(current_user)


@router.put("/me", response_model=ProfileOut)
def update_my_profile(
    data: ProfileUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # There is no user id in the URL on purpose: a user can only ever edit their own profile.
    if current_user.profile is None:
        current_user.profile = Profile()
    current_user.full_name = data.full_name
    current_user.profile.target_role = data.target_role
    current_user.profile.experience_level = data.experience_level
    current_user.profile.preferred_interview_type = data.preferred_interview_type
    db.commit()
    db.refresh(current_user)
    return build_profile_out(current_user)