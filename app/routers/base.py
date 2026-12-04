"""Base endpoints: root message and application health checks."""

import logging

from alembic.config import Config
from alembic.migration import MigrationContext
from alembic.script import ScriptDirectory
from fastapi import APIRouter, HTTPException, status
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.database import engine

logger = logging.getLogger(__name__)

base = APIRouter(prefix="", tags=["Base"])


def _check_readiness() -> None:
    """Verify database connectivity and that migrations are up to date."""
    config = Config("alembic.ini")
    script = ScriptDirectory.from_config(config)
    expected_heads = set(script.get_heads())

    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))
        current_heads = set(MigrationContext.configure(connection).get_current_heads())

    if current_heads != expected_heads:
        raise RuntimeError("Database migrations are not up to date.")


@base.get("/health/live")
def health_live() -> dict[str, str]:
    """Confirm that the application process is responding."""
    return {"status": "alive"}


@base.get("/health/ready")
def health_ready() -> dict[str, object]:
    """Verify that the application is ready to receive traffic."""
    try:
        _check_readiness()
    except (SQLAlchemyError, RuntimeError, OSError):
        logger.warning("Application readiness check failed.")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"status": "not_ready"},
        ) from None
    except Exception:
        logger.error("Unexpected error during readiness check.")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"status": "not_ready"},
        ) from None

    return {
        "status": "ready",
        "checks": {
            "database": "ok",
            "migrations": "ok",
        },
    }


@base.get("/health", include_in_schema=False)
def health() -> dict[str, str]:
    """Backward-compatible alias for liveness."""
    return health_live()


@base.get("/")
def hello() -> dict[str, str]:
    return {"message": "Hello, World!"}
