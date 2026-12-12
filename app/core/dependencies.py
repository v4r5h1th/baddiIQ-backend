from typing import Annotated
from uuid import UUID

from fastapi import Depends
from sqlalchemy.orm import Session

from app.core.security import get_current_claims
from app.db.session import get_db


DatabaseSession = Annotated[Session, Depends(get_db)]
CurrentClaims = Annotated[dict, Depends(get_current_claims)]


def claim_user_id(claims: dict) -> UUID:
    return UUID(str(claims["sub"]))
