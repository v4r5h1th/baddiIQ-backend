from uuid import UUID

from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.models.recording_sessions import RecordingSession, SessionParticipation
from app.models.users import User
from app.models.venues import Court, Venue


class SessionRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def begin_write(self) -> None:
        # SQLite has no row locks; acquire its write lock before reading session state.
        if self.db.get_bind().dialect.name == "sqlite":
            self.db.execute(text("BEGIN IMMEDIATE"))

    def user_exists(self, user_id: UUID) -> bool:
        return self.db.get(User, user_id) is not None

    def lock_court(self, court_id: UUID, *, require_active: bool = False) -> Court | None:
        query = select(Court).where(Court.id == court_id)
        if require_active:
            query = query.join(Venue).where(Court.is_active.is_(True), Venue.is_active.is_(True))
        return self.db.scalar(query.with_for_update(of=Court))

    def open_session(self, court_id: UUID) -> RecordingSession | None:
        return self.db.scalar(
            select(RecordingSession).where(
                RecordingSession.court_id == court_id,
                RecordingSession.closed_at.is_(None),
            )
        )

    def participation(self, participation_id: UUID, user_id: UUID) -> SessionParticipation | None:
        return self.db.scalar(
            select(SessionParticipation)
            .where(SessionParticipation.id == participation_id, SessionParticipation.user_id == user_id)
            .execution_options(populate_existing=True)
        )

    def active_participation(self, session_id: UUID, user_id: UUID) -> SessionParticipation | None:
        return self.db.scalar(
            select(SessionParticipation).where(
                SessionParticipation.session_id == session_id,
                SessionParticipation.user_id == user_id,
                SessionParticipation.left_at.is_(None),
            )
        )

    def active_for_user(self, user_id: UUID) -> list[tuple[SessionParticipation, RecordingSession]]:
        return [
            (participation, session)
            for participation, session in self.db.execute(
                select(SessionParticipation, RecordingSession)
                .join(RecordingSession, RecordingSession.id == SessionParticipation.session_id)
                .where(SessionParticipation.user_id == user_id, SessionParticipation.left_at.is_(None))
                .order_by(SessionParticipation.joined_at, SessionParticipation.id)
            )
        ]

    def get_session(self, session_id: UUID) -> RecordingSession:
        return self.db.scalars(
            select(RecordingSession)
            .where(RecordingSession.id == session_id)
            .execution_options(populate_existing=True)
        ).one()

    def active_count(self, session_id: UUID) -> int:
        return self.db.execute(
            select(func.count())
            .select_from(SessionParticipation)
            .where(SessionParticipation.session_id == session_id, SessionParticipation.left_at.is_(None))
        ).scalar_one()
