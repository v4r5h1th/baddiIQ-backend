from datetime import datetime
from typing import Literal, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class DeviceRegister(BaseModel):
    installation_id: str = Field(min_length=8, max_length=128)
    platform: Literal["ios", "android", "web"]
    name: Optional[str] = Field(default=None, max_length=120)
    push_token: Optional[str] = Field(default=None, max_length=4096)
    app_version: Optional[str] = Field(default=None, max_length=32)


class DeviceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    installation_id: str
    platform: str
    name: Optional[str] = None
    app_version: Optional[str] = None
    last_seen_at: datetime
    created_at: datetime
