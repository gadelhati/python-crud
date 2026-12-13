from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from threading import Barrier
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.database import SessionLocal, engine
from app.main import app
from app.models.user import User
from app.services.auth import ServiceAuth
from app.services.password import hash_password

pytestmark = pytest.mark.concurrency


def test_lockout_duration_is_fifteen_minutes() -> None:
    assert timedelta(minutes=15) == ServiceAuth.LOCKOUT_DURATION


@pytest.mark.postgresql
def test_simultaneous_failed_logins_lock_account(test_database) -> None:
    if engine.dialect.name != "postgresql":
        pytest.skip("Lockout race semantics are validated against PostgreSQL.")

    attempts = ServiceAuth.MAX_FAILED_ATTEMPTS
    suffix = uuid4().hex
    username = f"lockout_race_{suffix}"
    password = "LockoutRacePassword123!"
    url = f"/api/v{settings.api_version}/login"

    with SessionLocal() as db:
        user = User(
            username=username,
            email=f"lockout.race.{suffix}@example.com",
            password=hash_password(password),
            is_verified=True,
        )
        db.add(user)
        db.commit()
        user_id = user.id

    barrier = Barrier(attempts)

    def fail_login() -> int:
        with TestClient(app) as worker:
            barrier.wait(timeout=10)
            return worker.post(
                url, json={"username": username, "password": "WrongPassword123!"}
            ).status_code

    try:
        before = datetime.now(UTC)
        with ThreadPoolExecutor(max_workers=attempts) as pool:
            futures = [pool.submit(fail_login) for _ in range(attempts)]
            statuses = [future.result() for future in futures]

        assert statuses == [401] * attempts

        with SessionLocal() as db:
            stored = db.get(User, user_id)
            assert stored.failed_login_attempts == attempts
            assert stored.locked_until is not None
            locked_until = stored.locked_until
            if locked_until.tzinfo is None:
                locked_until = locked_until.replace(tzinfo=UTC)
            assert locked_until >= before + timedelta(minutes=14, seconds=59)
            assert locked_until <= datetime.now(UTC) + timedelta(minutes=15)

        with TestClient(app) as client:
            response = client.post(url, json={"username": username, "password": password})
        assert response.status_code == 401
    finally:
        with SessionLocal() as db:
            stored = db.get(User, user_id)
            if stored is not None:
                db.delete(stored)
                db.commit()
