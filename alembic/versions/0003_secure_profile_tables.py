"""Restrict direct access to profile tables on PostgreSQL.

Revision ID: 0003_secure_profiles
Revises: 0002_auth_profiles
"""

from typing import Sequence, Union

from alembic import op

revision: str = "0003_secure_profiles"
down_revision: Union[str, None] = "0002_auth_profiles"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    if op.get_context().dialect.name == "postgresql":
        op.execute('ALTER TABLE "users" ENABLE ROW LEVEL SECURITY')
        op.execute('ALTER TABLE "user_settings" ENABLE ROW LEVEL SECURITY')
        op.execute('REVOKE ALL ON TABLE "users", "user_settings" FROM PUBLIC')
        op.execute(
            """
            DO $$
            BEGIN
                IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'anon') THEN
                    REVOKE ALL ON TABLE "users", "user_settings" FROM anon;
                END IF;
                IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'authenticated') THEN
                    REVOKE ALL ON TABLE "users", "user_settings" FROM authenticated;
                END IF;
            END;
            $$;
            """
        )


def downgrade() -> None:
    if op.get_context().dialect.name == "postgresql":
        raise RuntimeError(
            "Downgrading would expose profile tables; remove them or "
            "establish equivalent access restrictions first."
        )
