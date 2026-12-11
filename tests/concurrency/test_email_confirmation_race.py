from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from app.database import SessionLocal, engine
from app.models.email_verification_token import EmailVerificationToken
from app.models.user import User
from app.services.email_verification import ServiceEmailVerification
from app.services.errors import ServiceError

pytestmark = [pytest.mark.concurrency, pytest.mark.postgresql]


def test_confirmation_token_can_only_be_used_once(test_database) -> None:
    if engine.dialect.name != "postgresql":
        pytest.skip("Confirmation race semantics are validated against PostgreSQL.")

    raw_token = uuid4().hex
    with SessionLocal() as db:
        user = User(
            username=f"confirm_race_{uuid4().hex}",
            email=f"{uuid4().hex}@example.com",
            password="unused",
        )
        db.add(user)
        db.flush()
        user_id = user.id
        db.add(
            EmailVerificationToken(
                user_id=user_id,
                email=user.email,
                token_hash=ServiceEmailVerification._hash_token(raw_token),
                expires_at=datetime.now(UTC) + timedelta(hours=1),
                assign_viewer=False,
            )
        )
        db.commit()

    def confirm() -> str:
        with SessionLocal() as db:
            try:
                ServiceEmailVerification(db).confirm(raw_token)
                db.commit()
                return "confirmed"
            except ServiceError as exc:
                db.rollback()
                return exc.code

    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(lambda _: confirm(), range(2)))
        assert sorted(results) == ["confirmed", "invalid_token"]
    finally:
        with SessionLocal() as db:
            user = db.get(User, user_id)
            if user is not None:
                db.delete(user)
                db.commit()
