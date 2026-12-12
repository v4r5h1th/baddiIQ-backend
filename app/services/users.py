from typing import Any
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.repositories.users import UserRepository
from app.schemas.users import UserRead, UserSettingsRead


class UserService:
    def __init__(self, db: Session) -> None:
        self.repository = UserRepository(db)

    def get_or_create(
        self,
        user_id: UUID,
        email: str,
        name: str | None = None,
    ) -> UserRead:
        user = self.repository.upsert_from_auth(user_id, email, name)
        return UserRead.model_validate(user)

    def get(self, user_id: UUID) -> UserRead:
        user = self.repository.get(user_id)
        if user is None:
            raise HTTPException(
                status_code=404,
                detail={"code": "user_not_found", "message": "User profile was not found"},
            )
        return UserRead.model_validate(user)

    def update_profile(self, user_id: UUID, updates: dict[str, Any]) -> UserRead:
        user = self.repository.get(user_id)
        if user is None:
            raise HTTPException(
                status_code=404,
                detail={"code": "user_not_found", "message": "User profile was not found"},
            )
        return UserRead.model_validate(self.repository.update_profile(user, updates))

    def update_settings(self, user_id: UUID, updates: dict[str, Any]) -> UserSettingsRead:
        user = self.repository.get(user_id)
        if user is None:
            raise HTTPException(
                status_code=404,
                detail={"code": "user_not_found", "message": "User profile was not found"},
            )
        settings = self.repository.update_settings(user, updates)
        return UserSettingsRead.model_validate(settings)
