import sqlite3
from collections.abc import Generator
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, event, select
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session, sessionmaker

import app.database as database
from app.config import settings
from app.dependencies import get_authenticated_user
from app.main import app
from app.models.audit import RoleAudit
from app.models.base import Base
from app.models.role import Role
from app.models.user import User

pytestmark = pytest.mark.integration


@pytest.fixture
def independent_role_client(tmp_path, monkeypatch) -> Generator[tuple[TestClient, Engine]]:
    engine = create_engine(
        f"sqlite:///{tmp_path / 'role_transactions.sqlite3'}",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(engine)
    monkeypatch.setattr(
        database, "SessionLocal", sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    )
    admin = User(
        id=uuid4(),
        username="transaction_admin",
        email="transaction-admin@example.com",
        password="hashed_password",
        roles=[Role(name="admin", is_system=True)],
    )
    with Session(engine, expire_on_commit=False) as db:
        db.add(admin)
        db.commit()
    monkeypatch.setitem(app.dependency_overrides, get_authenticated_user, lambda: admin)
    client = TestClient(app, raise_server_exceptions=False)
    try:
        yield client, engine
    finally:
        client.close()
        engine.dispose()


def test_role_creation_commits_role_and_audit(independent_role_client) -> None:
    client, engine = independent_role_client
    response = client.post(
        f"/api/v{settings.api_version}/role",
        json={"name": "transaction-test"},
    )

    assert response.status_code == 201, response.text
    with Session(engine) as db:
        role = db.scalar(select(Role).where(Role.name == "transaction-test"))
        assert role is not None
        assert str(role.id) == response.json()["id"]
        assert db.scalar(select(RoleAudit).where(RoleAudit.role_id == role.id)) is not None


def test_role_creation_reports_audit_commit_failure(independent_role_client) -> None:
    client, engine = independent_role_client

    @event.listens_for(engine, "before_cursor_execute")
    def fail_audit_insert(connection, cursor, statement, parameters, context, executemany):
        if statement.startswith("INSERT INTO entity_aud"):
            raise OperationalError(statement, parameters, sqlite3.OperationalError("audit failure"))

    response = client.post(
        f"/api/v{settings.api_version}/role",
        json={"name": "failed-transaction"},
    )

    assert response.status_code == 500, response.text
    with Session(engine) as db:
        assert db.scalar(select(Role).where(Role.name == "failed-transaction")) is None
