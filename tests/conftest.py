"""Shared fixtures with transaction isolation for API and service tests."""

from collections.abc import Callable, Generator
from uuid import uuid4

import pytest
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from fastapi.testclient import TestClient
from sqlalchemy import Engine, MetaData
from sqlalchemy.orm import Session

from alembic import command

# isort: off

# Configure the test environment before importing the application.
from tests.config import backend

from app.config import settings
from app.database import engine, get_db
from app.main import app

# Import all mapped models before touching Base.metadata.
from app.models.role import Role
from app.models.user import User
from app.rate_limit import limiter
from app.services.password import hash_password

# isort: on


def _drop_test_tables() -> None:
    """Remove todas as tabelas do banco de testes aprovado."""
    metadata = MetaData()
    metadata.reflect(bind=engine)
    metadata.drop_all(bind=engine)


def _apply_migrations() -> None:
    """Build the test schema exclusively through Alembic migrations."""
    config = Config("alembic.ini")
    command.upgrade(config, "head")


def _verify_migrations() -> None:
    """Ensure the database is at the current Alembic head."""
    config = Config("alembic.ini")
    script = ScriptDirectory.from_config(config)
    expected_revision = script.get_current_head()

    with engine.connect() as connection:
        actual_revision = MigrationContext.configure(connection).get_current_revision()

    if actual_revision != expected_revision:
        raise RuntimeError(
            f"Database migration mismatch: expected {expected_revision}, got {actual_revision}"
        )


def _assert_test_engine(test_engine: Engine) -> None:
    """Prevent destructive setup on any database other than the approved test target."""
    actual = test_engine.url

    if actual.get_backend_name() != backend:
        raise RuntimeError("Application engine differs from the validated test backend.")

    if backend == "sqlite" and actual.database not in {"./db_test.sqlite3", "db_test.sqlite3"}:
        raise RuntimeError("Refusing destructive setup on a database other than db_test.sqlite3.")

    if backend == "postgresql" and (
        actual.database != "app_test"
        or actual.host not in {"localhost", "127.0.0.1"}
        or actual.port not in {None, 5432}
    ):
        raise RuntimeError("Refusing destructive setup on an unapproved PostgreSQL database.")


@pytest.fixture(scope="session", autouse=True)
def test_database() -> Generator[None]:
    """Create the test database using Alembic migrations."""
    _assert_test_engine(engine)

    _drop_test_tables()
    _apply_migrations()
    _verify_migrations()

    yield

    _drop_test_tables()
    engine.dispose()


@pytest.fixture
def db_connection(test_database):
    """One outer transaction per test; application sessions join via savepoints."""
    connection = engine.connect()
    outer_transaction = connection.begin()
    try:
        yield connection
    finally:
        if outer_transaction.is_active:
            outer_transaction.rollback()
        connection.close()


@pytest.fixture
def db_session(db_connection) -> Generator[Session]:
    """Session for direct service/model assertions, rolled back after each test."""
    session = Session(
        bind=db_connection,
        join_transaction_mode="create_savepoint",
        expire_on_commit=False,
    )
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def client(db_connection) -> Generator[TestClient]:
    """HTTP client whose request sessions share the test's outer transaction."""

    def override_get_db() -> Generator[Session]:
        session = Session(
            bind=db_connection,
            join_transaction_mode="create_savepoint",
            expire_on_commit=False,
        )
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.pop(get_db, None)


@pytest.fixture
def concurrent_client(test_database) -> Generator[TestClient]:
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        _clear_committed_data()


@pytest.fixture(autouse=True)
def reset_rate_limiter() -> None:
    """Prevent SlowAPI counters from leaking between tests."""
    limiter.reset()


@pytest.fixture
def auth_headers(client: TestClient, db_session: Session) -> dict[str, str]:
    """Create an administrator inside the test transaction and authenticate it."""
    suffix = uuid4().hex
    username = f"test_admin_{suffix}"
    password = "TestAdminPassword123!"

    admin_role = db_session.query(Role).filter(Role.name == "admin").first()
    if admin_role is None:
        admin_role = Role(
            name="admin",
            description="Test administrator",
            is_default=False,
            is_system=True,
        )
        db_session.add(admin_role)
        db_session.flush()

    admin = User(
        username=username,
        email=f"test.admin.{suffix}@example.com",
        password=hash_password(password),
        first_name="Test",
        last_name="Administrator",
        is_verified=True,
        roles=[admin_role],
    )
    db_session.add(admin)
    db_session.flush()

    response = client.post(
        f"/api/v{settings.api_version}/login",
        json={"username": username, "password": password},
    )
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest.fixture
def user_factory(db_session: Session) -> Callable[..., User]:
    """Create a user in the current test transaction."""

    def factory(
        *,
        username: str | None = None,
        email: str | None = None,
        password: str = "UserPassword123!",
        roles: list[Role] | None = None,
        is_active: bool = True,
        is_verified: bool = True,
    ) -> User:
        suffix = uuid4().hex
        user = User(
            username=username or f"user_{suffix}",
            email=email or f"user.{suffix}@example.com",
            password=hash_password(password),
            first_name="Test",
            last_name="User",
            is_active=is_active,
            is_verified=is_verified,
            roles=roles or [],
        )
        db_session.add(user)
        db_session.flush()
        return user

    return factory


@pytest.fixture
def role_factory(db_session: Session) -> Callable[..., Role]:
    """Create a non-system role in the current test transaction."""

    def factory(
        *,
        name: str | None = None,
        permissions: list | None = None,
        is_default: bool = False,
        is_system: bool = False,
    ) -> Role:
        role = Role(
            name=name or f"role_{uuid4().hex}",
            description="Test role",
            permissions=permissions or [],
            is_default=is_default,
            is_system=is_system,
        )
        db_session.add(role)
        db_session.flush()
        return role

    return factory


@pytest.fixture
def permission_factory(db_session: Session):
    """Return an existing enum permission or create it for the current test."""
    from app.models.permission import Permission

    def factory(action):
        permission = db_session.query(Permission).filter(Permission.action == action).first()
        if permission is None:
            permission = Permission(name=action.value, action=action)
            db_session.add(permission)
            db_session.flush()
        return permission

    return factory


def authentication_headers(
    application_client: TestClient,
    username: str,
    password: str,
) -> dict[str, str]:
    response = application_client.post(
        f"/api/v{settings.api_version}/login",
        json={"username": username, "password": password},
    )
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def _clear_committed_data() -> None:
    """Remove dados commitados por testes que não usam a transação externa."""
    metadata = MetaData()
    metadata.reflect(bind=engine)
    with engine.begin() as connection:
        for table in reversed(metadata.sorted_tables):
            if table.name != "alembic_version":
                connection.execute(table.delete())
