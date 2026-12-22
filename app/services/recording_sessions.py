from datetime import datetime, timezone
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.recording_sessions import RecordingSession, SessionParticipation
from app.repositories.recording_sessions import SessionRepository
from app.schemas.recording_sessions import ParticipationRead


def _utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _participation_read(
    participation: SessionParticipation, session: RecordingSession
) -> ParticipationRead:
    return ParticipationRead(
        id=participation.id,
        session_id=session.id,
        court_id=session.court_id,
        joined_at=_utc(participation.joined_at),
        left_at=_utc(participation.left_at) if participation.left_at is not None else None,
        session_status="closed" if session.closed_at is not None else "open",
    )


class SessionService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repository = SessionRepository(db)

    def join(self, user_id: UUID, court_id: UUID) -> ParticipationRead:
        self.repository.begin_write()
        if not self.repository.user_exists(user_id):
            raise HTTPException(
                status_code=404, detail={"code": "user_not_found", "message": "User profile was not found"}
            )
        if self.repository.lock_court(court_id, require_active=True) is None:
            raise HTTPException(
                status_code=404, detail={"code": "court_not_found", "message": "Court was not found"}
            )

        session = self.repository.open_session(court_id)
        if session is None:
            session = RecordingSession(court_id=court_id)
            self.db.add(session)
            self.db.flush()

        participation = self.repository.active_participation(session.id, user_id)
        if participation is None:
            participation = SessionParticipation(session_id=session.id, user_id=user_id)
            self.db.add(participation)
            self.db.flush()

        result = _participation_read(participation, session)
        self.db.commit()
        return result

    def leave(self, user_id: UUID, participation_id: UUID) -> ParticipationRead:
        self.repository.begin_write()
        participation = self.repository.participation(participation_id, user_id)
        if participation is None:
            raise HTTPException(
                status_code=404,
                detail={"code": "participation_not_found", "message": "Participation was not found"},
            )
        session = self.repository.get_session(participation.session_id)
        self.repository.lock_court(session.court_id)
        participation = self.repository.participation(participation_id, user_id)
        assert participation is not None
        session = self.repository.get_session(participation.session_id)

        if participation.left_at is None:
            participation.left_at = datetime.now(timezone.utc)
            self.db.flush()
            if self.repository.active_count(session.id) == 0:
                session.closed_at = participation.left_at
                self.db.flush()

        result = _participation_read(participation, session)
        self.db.commit()
        return result

    def get(self, user_id: UUID, participation_id: UUID) -> ParticipationRead:
        participation = self.repository.participation(participation_id, user_id)
        if participation is None:
            raise HTTPException(
                status_code=404,
                detail={"code": "participation_not_found", "message": "Participation was not found"},
            )
        return _participation_read(participation, self.repository.get_session(participation.session_id))

    def list_active(self, user_id: UUID) -> list[ParticipationRead]:
        return [
            _participation_read(participation, session)
            for participation, session in self.repository.active_for_user(user_id)
        ]
