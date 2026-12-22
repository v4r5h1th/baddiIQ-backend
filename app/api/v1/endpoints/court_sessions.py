from uuid import UUID

from fastapi import APIRouter, Depends

from app.core.dependencies import DatabaseSession, claim_user_id
from app.core.security import get_current_claims
from app.schemas.recording_sessions import ParticipationRead, SessionJoin
from app.services.recording_sessions import SessionService

router = APIRouter()


@router.post("/join", response_model=ParticipationRead)
def join_session(
    payload: SessionJoin,
    db: DatabaseSession,
    claims: dict = Depends(get_current_claims),
) -> ParticipationRead:
    return SessionService(db).join(claim_user_id(claims), payload.court_id)


@router.get("/participations/me", response_model=list[ParticipationRead])
def list_active_participations(
    db: DatabaseSession,
    claims: dict = Depends(get_current_claims),
) -> list[ParticipationRead]:
    return SessionService(db).list_active(claim_user_id(claims))


@router.get("/participations/{participation_id}", response_model=ParticipationRead)
def get_participation(
    participation_id: UUID,
    db: DatabaseSession,
    claims: dict = Depends(get_current_claims),
) -> ParticipationRead:
    return SessionService(db).get(claim_user_id(claims), participation_id)


@router.post("/participations/{participation_id}/leave", response_model=ParticipationRead)
def leave_session(
    participation_id: UUID,
    db: DatabaseSession,
    claims: dict = Depends(get_current_claims),
) -> ParticipationRead:
    return SessionService(db).leave(claim_user_id(claims), participation_id)
