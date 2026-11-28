"""PostgreSQL integration tests for database schema configuration."""

import pytest
from sqlalchemy import text

from app.config import settings
from app.database import engine
from tests.config import backend

pytestmark = [
    pytest.mark.integration,
    pytest.mark.postgresql,
    pytest.mark.skipif(
        backend != "postgresql",
        reason="These tests require PostgreSQL.",
    ),
]


def test_postgresql_connection_uses_configured_schema() -> None:
    with engine.connect() as connection:
        current_schema = connection.scalar(text("SELECT current_schema()"))

    assert current_schema == settings.database_schema


def test_configured_database_schema_exists() -> None:
    with engine.connect() as connection:
        schema_exists = connection.scalar(
            text(
                """
                SELECT EXISTS (
                    SELECT 1
                    FROM information_schema.schemata
                    WHERE schema_name = :schema
                )
                """
            ),
            {"schema": settings.database_schema},
        )

    assert schema_exists is True


def test_migrations_create_tables_in_configured_schema() -> None:
    with engine.connect() as connection:
        tables = set(
            connection.scalars(
                text(
                    """
                    SELECT table_name
                    FROM information_schema.tables
                    WHERE table_schema = :schema
                    """
                ),
                {"schema": settings.database_schema},
            )
        )

    assert "alembic_version" in tables
    assert "users" in tables


def test_application_tables_are_not_created_in_public_schema() -> None:
    if settings.database_schema == "public":
        pytest.skip("A non-public schema is required for this assertion.")

    with engine.connect() as connection:
        users_table_exists = connection.scalar(
            text(
                """
                SELECT EXISTS (
                    SELECT 1
                    FROM information_schema.tables
                    WHERE table_schema = 'public'
                      AND table_name = 'users'
                )
                """
            )
        )

    assert users_table_exists is False
