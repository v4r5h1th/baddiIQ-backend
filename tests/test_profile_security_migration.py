import os
import subprocess
import sys


def run_migration(database_url: str, *args: str) -> subprocess.CompletedProcess[str]:
    environment = os.environ.copy()
    environment["BADDYIQ_DATABASE_URL"] = database_url
    return subprocess.run(
        [sys.executable, "-m", "alembic", *args],
        env=environment,
        capture_output=True,
        text=True,
        check=True,
    )


def test_postgresql_migration_restricts_both_profile_tables():
    result = run_migration("postgresql+psycopg://localhost/test", "upgrade", "head", "--sql")

    assert 'ALTER TABLE "users" ENABLE ROW LEVEL SECURITY' in result.stdout
    assert 'ALTER TABLE "user_settings" ENABLE ROW LEVEL SECURITY' in result.stdout
    assert 'REVOKE ALL ON TABLE "users", "user_settings" FROM PUBLIC' in result.stdout
    assert 'REVOKE ALL ON TABLE "users", "user_settings" FROM anon' in result.stdout
    assert 'REVOKE ALL ON TABLE "users", "user_settings" FROM authenticated' in result.stdout
    for table in ("venues", "courts", "devices"):
        assert f'ALTER TABLE "{table}" ENABLE ROW LEVEL SECURITY' in result.stdout
    assert 'REVOKE ALL ON TABLE "venues", "courts", "devices" FROM PUBLIC' in result.stdout
    assert 'REVOKE ALL ON TABLE "venues", "courts", "devices" FROM anon' in result.stdout
    assert 'REVOKE ALL ON TABLE "venues", "courts", "devices" FROM authenticated' in result.stdout
    for table in ("recording_sessions", "session_participations"):
        assert f'ALTER TABLE "{table}" ENABLE ROW LEVEL SECURITY' in result.stdout
    for role in ("PUBLIC", "anon", "authenticated"):
        assert f'REVOKE ALL ON TABLE "recording_sessions", "session_participations" FROM {role}' in result.stdout
    assert "CREATE UNIQUE INDEX uq_recording_sessions_open_court ON recording_sessions (court_id) WHERE closed_at IS NULL" in result.stdout
    assert "CREATE UNIQUE INDEX uq_session_participations_active_user ON session_participations (session_id, user_id) WHERE left_at IS NULL" in result.stdout


def test_sqlite_can_upgrade_existing_profile_schema(tmp_path):
    database_url = f"sqlite:///{tmp_path / 'test.db'}"
    run_migration(database_url, "upgrade", "0002_auth_profiles")
    run_migration(database_url, "upgrade", "head")
    result = run_migration(database_url, "current")

    assert "0005_sessions (head)" in result.stdout
    run_migration(database_url, "downgrade", "0004_venues_devices")
    assert "0004_venues_devices" in run_migration(database_url, "current").stdout
