import os
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier, Event
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker

from app.core.security import get_current_claims
from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.models.recording_sessions import RecordingSession, SessionParticipation
from app.models.users import User
from app.models.venues import Court, Venue
from app.repositories.recording_sessions import SessionRepository
from app.services.recording_sessions import SessionService


def _claims(user_id):
    async def claims():
        return {"sub": str(user_id)}

    app.dependency_overrides[get_current_claims] = claims


def _seed(db):
    users = [uuid4(), uuid4(), uuid4()]
    venue_id, inactive_venue_id = uuid4(), uuid4()
    court_ids = [uuid4(), uuid4(), uuid4()]
    db.add_all([User(id=user_id, email=f"{user_id}@example.com") for user_id in users])
    db.add_all(
        [
            Venue(id=venue_id, name="Open", latitude=0, longitude=0, is_active=True),
            Venue(id=inactive_venue_id, name="Closed", latitude=0, longitude=0, is_active=False),
            Court(id=court_ids[0], venue_id=venue_id, number=1, is_active=True),
            Court(id=court_ids[1], venue_id=venue_id, number=2, is_active=False),
            Court(id=court_ids[2], venue_id=inactive_venue_id, number=1, is_active=True),
        ]
    )
    db.commit()
    return users, court_ids


def test_shared_session_lifecycle_and_privacy(client):
    db = next(app.dependency_overrides[get_db]())
    users, courts = _seed(db)
    db.close()
    join_url = "/api/v1/court-sessions/join"
    assert client.post(join_url, json={"court_id": str(courts[0])}).status_code == 401

    _claims(users[0])
    for court_id in [courts[1], courts[2], uuid4()]:
        assert client.post(join_url, json={"court_id": str(court_id)}).status_code == 404
    assert client.post(join_url, json={"court_id": "not-a-uuid"}).status_code == 422

    first = client.post(join_url, json={"court_id": str(courts[0])}).json()
    assert set(first) == {"id", "session_id", "court_id", "joined_at", "left_at", "session_status"}
    assert first["session_status"] == "open"
    assert first["left_at"] is None
    assert client.post(join_url, json={"court_id": str(courts[0])}).json() == first

    _claims(users[1])
    second = client.post(join_url, json={"court_id": str(courts[0])}).json()
    assert second["session_id"] == first["session_id"]
    assert second["id"] != first["id"]
    assert client.get("/api/v1/court-sessions/participations/me").json() == [second]
    first_url = f"/api/v1/court-sessions/participations/{first['id']}"
    assert client.get(first_url).status_code == 404
    assert client.post(f"{first_url}/leave").status_code == 404

    _claims(users[0])
    left = client.post(f"{first_url}/leave").json()
    assert left["left_at"] is not None
    assert left["session_status"] == "open"
    assert client.get("/api/v1/court-sessions/participations/me").json() == []
    assert client.post(f"{first_url}/leave").json() == left

    rejoined = client.post(join_url, json={"court_id": str(courts[0])}).json()
    assert rejoined["id"] != first["id"]
    assert rejoined["session_id"] == first["session_id"]
    assert client.post(f"{first_url}/leave").json() == left
    assert client.get("/api/v1/court-sessions/participations/me").json() == [rejoined]

    _claims(users[1])
    second_url = f"/api/v1/court-sessions/participations/{second['id']}"
    assert client.post(f"{second_url}/leave").json()["session_status"] == "open"
    _claims(users[0])
    rejoined_url = f"/api/v1/court-sessions/participations/{rejoined['id']}"
    last_leave = client.post(f"{rejoined_url}/leave").json()
    assert last_leave["session_status"] == "closed"
    assert client.post(f"{rejoined_url}/leave").json() == last_leave
    assert client.get(first_url).json()["session_status"] == "closed"

    new_session = client.post(join_url, json={"court_id": str(courts[0])}).json()
    assert new_session["session_id"] != first["session_id"]
    assert new_session["session_status"] == "open"


def test_join_requires_profile(client):
    db = next(app.dependency_overrides[get_db]())
    _, courts = _seed(db)
    db.close()
    _claims(uuid4())
    response = client.post("/api/v1/court-sessions/join", json={"court_id": str(courts[0])})
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "user_not_found"


def test_concurrent_join_and_last_leave_keep_one_open_session(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'sessions.db'}")
    Base.metadata.create_all(engine)
    _exercise_concurrent_sessions(engine)
    engine.dispose()


def test_postgresql_concurrent_join_and_leave():
    database_url = os.getenv("BADDYIQ_TEST_DATABASE_URL")
    if not database_url:
        pytest.skip("Set BADDYIQ_TEST_DATABASE_URL to an isolated local PostgreSQL test database")
    url = make_url(database_url)
    socket_host = url.query.get("host", "")
    assert url.drivername == "postgresql+psycopg"
    assert url.database == "baddyiq_session_test"
    assert set(url.query).issubset({"host", "port"})
    assert (url.host in ("localhost", "127.0.0.1") and not socket_host) or (
        url.host is None and isinstance(socket_host, str) and socket_host.startswith("/")
    )
    engine = create_engine(url)
    try:
        _exercise_concurrent_sessions(engine)
    finally:
        engine.dispose()


def _exercise_concurrent_sessions(engine):
    make_session = sessionmaker(bind=engine, autoflush=False)
    with make_session() as db:
        users, courts = _seed(db)

    started = Event()

    def blocked_join():
        with make_session() as db:
            started.set()
            return SessionService(db).join(users[0], courts[0])

    with make_session() as lock_db, ThreadPoolExecutor(max_workers=1) as pool:
        repository = SessionRepository(lock_db)
        repository.begin_write()
        assert repository.lock_court(courts[0]) is not None
        pending = pool.submit(blocked_join)
        assert started.wait(timeout=5)
        with pytest.raises(TimeoutError):
            pending.result(timeout=0.2)
        lock_db.commit()
        first = pending.result(timeout=10)

    barrier = Barrier(2)

    def leave():
        with make_session() as db:
            barrier.wait(timeout=5)
            return SessionService(db).leave(users[0], first.id)

    def join():
        with make_session() as db:
            barrier.wait(timeout=5)
            return SessionService(db).join(users[1], courts[0])

    with ThreadPoolExecutor(max_workers=2) as pool:
        leaving = pool.submit(leave)
        joining = pool.submit(join)
        leaving.result(timeout=10)
        second = joining.result(timeout=10)

    with make_session() as db:
        open_sessions = db.scalars(
            select(RecordingSession).where(
                RecordingSession.court_id == courts[0], RecordingSession.closed_at.is_(None)
            )
        ).all()
        active = db.scalars(
            select(SessionParticipation)
            .join(RecordingSession)
            .where(RecordingSession.court_id == courts[0], SessionParticipation.left_at.is_(None))
        ).all()
        assert len(open_sessions) == 1
        assert open_sessions[0].id == second.session_id
        assert [(p.id, p.user_id) for p in active] == [(second.id, users[1])]

    def join_same_user():
        with make_session() as db:
            barrier.wait(timeout=5)
            return SessionService(db).join(users[2], courts[0])

    with ThreadPoolExecutor(max_workers=2) as pool:
        joins = [pool.submit(join_same_user) for _ in range(2)]
        third, duplicate = [future.result(timeout=10) for future in joins]
    assert third.id == duplicate.id
    assert third.session_id == second.session_id

    def leave_user(user_id, participation_id):
        with make_session() as db:
            barrier.wait(timeout=5)
            return SessionService(db).leave(user_id, participation_id)

    with ThreadPoolExecutor(max_workers=2) as pool:
        leaves = [
            pool.submit(leave_user, users[1], second.id),
            pool.submit(leave_user, users[2], third.id),
        ]
        results = [future.result(timeout=10) for future in leaves]
    assert sorted(result.session_status for result in results) == ["closed", "open"]
    with make_session() as db:
        assert db.scalars(
            select(RecordingSession).where(
                RecordingSession.court_id == courts[0], RecordingSession.closed_at.is_(None)
            )
        ).all() == []
        assert db.scalars(
            select(SessionParticipation)
            .join(RecordingSession)
            .where(RecordingSession.court_id == courts[0], SessionParticipation.left_at.is_(None))
        ).all() == []
