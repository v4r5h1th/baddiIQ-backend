from datetime import datetime
from typing import Literal, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field

PlayingHand = Literal["left", "right"]
SkillLevel = Literal["beginner", "intermediate", "advanced", "competitive", "professional"]


class UserSettingsRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    theme: Literal["midnight", "forest", "sunset"] = "midnight"
    push_notifications: bool = True
    language: str = "en"
    streaming_quality: Literal["480p", "720p", "1080p"] = "1080p"
    download_quality: Literal["480p", "720p", "1080p"] = "720p"
    auto_download_new_matches: bool = False
    data_saver_mode: bool = False


class UserSettingsUpdate(BaseModel):
    theme: Optional[Literal["midnight", "forest", "sunset"]] = None
    push_notifications: Optional[bool] = None
    language: Optional[str] = Field(default=None, max_length=16)
    streaming_quality: Optional[Literal["480p", "720p", "1080p"]] = None
    download_quality: Optional[Literal["480p", "720p", "1080p"]] = None
    auto_download_new_matches: Optional[bool] = None
    data_saver_mode: Optional[bool] = None


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: EmailStr
    name: Optional[str] = None
    age: Optional[int] = None
    country_code: Optional[str] = None
    profile_image_url: Optional[str] = None
    playing_hand: Optional[PlayingHand] = None
    skill_level: Optional[SkillLevel] = None
    playing_goals: Optional[str] = None
    onboarding_completed: bool = False
    created_at: datetime
    updated_at: datetime
    settings: Optional[UserSettingsRead] = None


class UserUpdate(BaseModel):
    name: Optional[str] = Field(default=None, max_length=120)
    age: Optional[int] = Field(default=None, ge=5, le=120)
    country_code: Optional[str] = Field(default=None, min_length=2, max_length=2)
    profile_image_url: Optional[str] = Field(default=None, max_length=2048)
    playing_hand: Optional[PlayingHand] = None
    skill_level: Optional[SkillLevel] = None
    playing_goals: Optional[str] = Field(default=None, max_length=1000)
    onboarding_completed: Optional[bool] = None
