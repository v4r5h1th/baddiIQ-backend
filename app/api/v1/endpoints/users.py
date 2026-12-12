from fastapi import APIRouter, Depends

from app.core.dependencies import DatabaseSession
from app.core.security import get_current_claims
from app.core.dependencies import claim_user_id
from app.schemas.users import (
    UserRead,
    UserSettingsRead,
    UserSettingsUpdate,
    UserUpdate,
)
from app.services.users import UserService

router = APIRouter()


@router.get("/me", response_model=UserRead)
async def get_current_user(
    db: DatabaseSession,
    claims: dict = Depends(get_current_claims),
) -> UserRead:
    user_id = claim_user_id(claims)
    email = claims.get("email")
    if not email:
        email = "unknown@baddyiq.local"
    name = None
    user_metadata = claims.get("user_metadata")
    if isinstance(user_metadata, dict):
        name = user_metadata.get("name")
    return UserService(db).get_or_create(user_id, email, name)


@router.patch("/me", response_model=UserRead)
async def update_current_user(
    payload: UserUpdate,
    db: DatabaseSession,
    claims: dict = Depends(get_current_claims),
) -> UserRead:
    user_id = claim_user_id(claims)
    updates = payload.model_dump(exclude_unset=True)
    return UserService(db).update_profile(user_id, updates)


@router.get("/me/settings", response_model=UserSettingsRead)
async def get_current_user_settings(
    db: DatabaseSession,
    claims: dict = Depends(get_current_claims),
) -> UserSettingsRead:
    user_id = claim_user_id(claims)
    email = claims.get("email", "unknown@baddyiq.local")
    user = UserService(db).get_or_create(user_id, email)
    if user.settings is None:
        return UserSettingsRead()
    return user.settings


@router.patch("/me/settings", response_model=UserSettingsRead)
async def update_current_user_settings(
    payload: UserSettingsUpdate,
    db: DatabaseSession,
    claims: dict = Depends(get_current_claims),
) -> UserSettingsRead:
    user_id = claim_user_id(claims)
    email = claims.get("email", "unknown@baddyiq.local")
    UserService(db).get_or_create(user_id, email)
    updates = payload.model_dump(exclude_unset=True)
    return UserService(db).update_settings(user_id, updates)
