from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel


class SessionJoin(BaseModel):
    court_id: UUID


class ParticipationRead(BaseModel):
    id: UUID
    session_id: UUID
    court_id: UUID
    joined_at: datetime
    left_at: datetime | None
    session_status: Literal["open", "closed"]
