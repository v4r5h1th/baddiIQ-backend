"""Add shared recording session and participation state.

Revision ID: 0005_sessions
Revises: 0004_venues_devices
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0005_sessions"
down_revision: Union[str, None] = "0004_venues_devices"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "recording_sessions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("court_id", sa.Uuid(), nullable=False),
        sa.Column("opened_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("closed_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["court_id"], ["courts.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "uq_recording_sessions_open_court",
        "recording_sessions",
        ["court_id"],
        unique=True,
        postgresql_where=sa.text("closed_at IS NULL"),
        sqlite_where=sa.text("closed_at IS NULL"),
    )
    op.create_table(
        "session_participations",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("session_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("joined_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("left_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["session_id"], ["recording_sessions.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_session_participations_user_id", "session_participations", ["user_id"])
    op.create_index(
        "uq_session_participations_active_user",
        "session_participations",
        ["session_id", "user_id"],
        unique=True,
        postgresql_where=sa.text("left_at IS NULL"),
        sqlite_where=sa.text("left_at IS NULL"),
    )

    if op.get_context().dialect.name == "postgresql":
        op.execute('ALTER TABLE "recording_sessions" ENABLE ROW LEVEL SECURITY')
        op.execute('ALTER TABLE "session_participations" ENABLE ROW LEVEL SECURITY')
        op.execute('REVOKE ALL ON TABLE "recording_sessions", "session_participations" FROM PUBLIC')
        op.execute(
            """
            DO $$
            BEGIN
                IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'anon') THEN
                    REVOKE ALL ON TABLE "recording_sessions", "session_participations" FROM anon;
                END IF;
                IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'authenticated') THEN
                    REVOKE ALL ON TABLE "recording_sessions", "session_participations" FROM authenticated;
                END IF;
            END;
            $$;
            """
        )


def downgrade() -> None:
    op.drop_index("uq_session_participations_active_user", table_name="session_participations")
    op.drop_index("ix_session_participations_user_id", table_name="session_participations")
    op.drop_table("session_participations")
    op.drop_index("uq_recording_sessions_open_court", table_name="recording_sessions")
    op.drop_table("recording_sessions")
