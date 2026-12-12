from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.users import User, UserSettings


class UserRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, user_id: UUID) -> User | None:
        return self.db.scalar(select(User).where(User.id == user_id))

    def get_by_email(self, email: str) -> User | None:
        return self.db.scalar(select(User).where(User.email == email))

    def upsert_from_auth(
        self,
        user_id: UUID,
        email: str,
        name: str | None = None,
    ) -> User:
        user = self.get(user_id)
        if user is None:
            user = User(id=user_id, email=email, name=name)
            self.db.add(user)
            self.db.flush()
        else:
            if email:
                user.email = email
            if name and not user.name:
                user.name = name
        if user.settings is None:
            user.settings = UserSettings(user_id=user.id)
        self.db.commit()
        self.db.refresh(user)
        return user

    def update_profile(self, user: User, updates: dict[str, Any]) -> User:
        for field, value in updates.items():
            setattr(user, field, value)
        self.db.commit()
        self.db.refresh(user)
        return user

    def update_settings(
        self,
        user: User,
        updates: dict[str, Any],
    ) -> UserSettings:
        if user.settings is None:
            user.settings = UserSettings(user_id=user.id)
        for field, value in updates.items():
            setattr(user.settings, field, value)
        self.db.commit()
        self.db.refresh(user.settings)
        return user.settings
