"""Centralized mapping of database exceptions to service errors."""

import logging
import sqlite3
from collections.abc import Callable

from sqlalchemy.exc import (
    DataError,
    DisconnectionError,
    IntegrityError,
    OperationalError,
    ProgrammingError,
    SQLAlchemyError,
)
from sqlalchemy.exc import TimeoutError as SQLAlchemyTimeoutError
from sqlalchemy.orm import Session
from sqlalchemy.orm.exc import StaleDataError

from app.services.errors import ServiceError

logger = logging.getLogger(__name__)


class DatabaseErrorMapper:
    """Maps SQLAlchemy exceptions to business-level ServiceError codes."""

    # PostgreSQL SQLSTATE codes.
    PG_UNIQUE_VIOLATION = "23505"
    PG_FOREIGN_KEY_VIOLATION = "23503"
    PG_NOT_NULL_VIOLATION = "23502"
    PG_CHECK_VIOLATION = "23514"
    PG_EXCLUSION_VIOLATION = "23P01"

    # PostgreSQL transaction concurrency errors.
    PG_SERIALIZATION_FAILURE = "40001"
    PG_DEADLOCK_DETECTED = "40P01"

    @staticmethod
    def _get_original_error(error: SQLAlchemyError) -> Exception | None:
        """Return the original DB-API exception."""
        original = getattr(error, "orig", None)
        return original if isinstance(original, Exception) else None

    @classmethod
    def _get_sqlstate(cls, error: SQLAlchemyError) -> str | None:
        """Extract PostgreSQL SQLSTATE from the original driver exception."""
        original = cls._get_original_error(error)
        if original is None:
            return None

        sqlstate = getattr(original, "sqlstate", None)
        if sqlstate is None:
            sqlstate = getattr(original, "pgcode", None)

        return sqlstate

    @classmethod
    def _get_sqlite_errorcode(cls, error: SQLAlchemyError) -> int | None:
        """Extract SQLite extended error code from the original exception."""
        original = cls._get_original_error(error)
        if original is None:
            return None

        return getattr(original, "sqlite_errorcode", None)

    @classmethod
    def _map_integrity_error(
        cls,
        error: IntegrityError,
        entity_name: str,
        operation: str,
    ) -> ServiceError:
        """Map integrity violations using driver-specific error codes."""
        sqlstate = cls._get_sqlstate(error)
        sqlite_code = cls._get_sqlite_errorcode(error)

        if sqlstate == cls.PG_UNIQUE_VIOLATION or sqlite_code in {
            sqlite3.SQLITE_CONSTRAINT_UNIQUE,
            sqlite3.SQLITE_CONSTRAINT_PRIMARYKEY,
        }:
            logger.warning(
                "Unique constraint violation on %s during %s",
                entity_name,
                operation,
            )
            return ServiceError(
                f"Duplicate {entity_name.lower()}: resource already exists",
                code="conflict",
            )

        if sqlstate == cls.PG_FOREIGN_KEY_VIOLATION or sqlite_code == (
            sqlite3.SQLITE_CONSTRAINT_FOREIGNKEY
        ):
            logger.warning(
                "Foreign key violation on %s during %s",
                entity_name,
                operation,
            )
            return ServiceError(
                f"Cannot {operation} {entity_name.lower()}: referenced resource not found",
                code="conflict",
            )

        if sqlstate == cls.PG_NOT_NULL_VIOLATION or sqlite_code == (
            sqlite3.SQLITE_CONSTRAINT_NOTNULL
        ):
            logger.warning(
                "NOT NULL constraint violation on %s during %s",
                entity_name,
                operation,
            )
            return ServiceError(
                f"Required field missing on {entity_name.lower()}",
                code="validation_error",
            )

        if sqlstate == cls.PG_CHECK_VIOLATION or sqlite_code == (sqlite3.SQLITE_CONSTRAINT_CHECK):
            logger.warning(
                "CHECK constraint violation on %s during %s",
                entity_name,
                operation,
            )
            return ServiceError(
                f"Invalid data for {entity_name.lower()}",
                code="validation_error",
            )

        if sqlstate == cls.PG_EXCLUSION_VIOLATION:
            logger.warning(
                "Exclusion constraint violation on %s during %s",
                entity_name,
                operation,
            )
            return ServiceError(
                f"Data conflict on {entity_name.lower()}",
                code="conflict",
            )

        logger.warning(
            "Unclassified integrity violation on %s during %s",
            entity_name,
            operation,
        )
        return ServiceError(
            f"Data conflict on {entity_name.lower()}",
            code="conflict",
        )

    @classmethod
    def map_database_error(
        cls,
        error: SQLAlchemyError,
        entity_name: str,
        operation: str = "operation",
    ) -> ServiceError:
        """Convert SQLAlchemy exceptions into application-level errors."""

        if isinstance(error, IntegrityError):
            return cls._map_integrity_error(error, entity_name, operation)

        if isinstance(error, StaleDataError):
            logger.warning("Stale data on %s during %s", entity_name, operation)
            return ServiceError(
                f"{entity_name} was modified by another transaction",
                code="conflict",
            )

        if isinstance(error, OperationalError):
            sqlstate = cls._get_sqlstate(error)
            sqlite_code = cls._get_sqlite_errorcode(error)

            if sqlstate in {
                cls.PG_SERIALIZATION_FAILURE,
                cls.PG_DEADLOCK_DETECTED,
            }:
                logger.warning(
                    "Transaction concurrency conflict on %s during %s",
                    entity_name,
                    operation,
                )
                return ServiceError(
                    f"{entity_name} could not be modified due to a concurrent transaction",
                    code="conflict",
                )

            if sqlite_code is not None:
                primary_code = sqlite_code & 0xFF

                if primary_code in {
                    sqlite3.SQLITE_BUSY,
                    sqlite3.SQLITE_LOCKED,
                }:
                    logger.warning(
                        "SQLite locking conflict on %s during %s",
                        entity_name,
                        operation,
                    )
                    return ServiceError(
                        f"{entity_name} could not be modified due to a concurrent transaction",
                        code="conflict",
                    )

            logger.error(
                "Operational database error on %s during %s",
                entity_name,
                operation,
            )
            return ServiceError(
                "Database temporarily unavailable, please try again",
                code="service_error",
            )

        if isinstance(error, DataError):
            logger.error("Database data error on %s during %s", entity_name, operation)
            return ServiceError(
                "Database operation failed",
                code="service_error",
            )

        if isinstance(error, ProgrammingError):
            logger.error(
                "Database programming error on %s during %s",
                entity_name,
                operation,
            )
            return ServiceError(
                "Database operation failed due to SQL or permission error",
                code="service_error",
            )

        if isinstance(error, DisconnectionError):
            logger.error("Database disconnection on %s during %s", entity_name, operation)
            return ServiceError(
                "Database connection lost, please try again",
                code="service_error",
            )

        if isinstance(error, SQLAlchemyTimeoutError):
            logger.error("Database timeout on %s during %s", entity_name, operation)
            return ServiceError(
                "Query timeout, please try again",
                code="service_error",
            )

        logger.error(
            "Unclassified SQLAlchemy error on %s during %s: %s",
            entity_name,
            operation,
            type(error).__name__,
        )
        return ServiceError(
            "Unexpected database error",
            code="service_error",
        )


def execute_database_operation[T](
    db: Session,
    entity_name: str,
    operation: str,
    callback: Callable[[], T],
) -> T:
    """Execute a database operation with centralized error handling."""
    try:
        return callback()
    except SQLAlchemyError as exc:
        db.rollback()
        raise DatabaseErrorMapper.map_database_error(
            exc,
            entity_name,
            operation=operation,
        ) from exc
