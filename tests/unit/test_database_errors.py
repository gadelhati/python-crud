import sqlite3

import pytest
from sqlalchemy.exc import DataError, IntegrityError, OperationalError, SQLAlchemyError
from sqlalchemy.orm.exc import StaleDataError

from app.services.database_errors import DatabaseErrorMapper
from app.services.errors import ServiceError

pytestmark = pytest.mark.unit


def _integrity_error(original: Exception) -> IntegrityError:
    return IntegrityError("statement", {}, original)


def _operational_error(original: Exception) -> OperationalError:
    return OperationalError("statement", {}, original)


@pytest.mark.parametrize(
    ("sqlstate", "expected_code"),
    [
        ("23505", "conflict"),
        ("23503", "conflict"),
        ("23502", "validation_error"),
        ("23514", "validation_error"),
        ("23P01", "conflict"),
    ],
)
def test_postgresql_integrity_errors_are_mapped(sqlstate, expected_code):
    original = Exception("driver error")
    original.sqlstate = sqlstate

    result = DatabaseErrorMapper.map_database_error(
        _integrity_error(original),
        "User",
        "create",
    )

    assert isinstance(result, ServiceError)
    assert result.code == expected_code


@pytest.mark.parametrize(
    ("sqlite_code", "expected_code"),
    [
        (sqlite3.SQLITE_CONSTRAINT_UNIQUE, "conflict"),
        (sqlite3.SQLITE_CONSTRAINT_PRIMARYKEY, "conflict"),
        (sqlite3.SQLITE_CONSTRAINT_FOREIGNKEY, "conflict"),
        (sqlite3.SQLITE_CONSTRAINT_NOTNULL, "validation_error"),
        (sqlite3.SQLITE_CONSTRAINT_CHECK, "validation_error"),
    ],
)
def test_sqlite_integrity_errors_are_mapped(sqlite_code, expected_code):
    original = Exception("driver error")
    original.sqlite_errorcode = sqlite_code

    result = DatabaseErrorMapper.map_database_error(
        _integrity_error(original),
        "User",
        "create",
    )

    assert result.code == expected_code


@pytest.mark.parametrize(
    "sqlstate",
    ["40001", "40P01"],
)
def test_postgresql_transaction_conflicts_are_mapped(sqlstate):
    original = Exception("transaction error")
    original.sqlstate = sqlstate

    result = DatabaseErrorMapper.map_database_error(
        _operational_error(original),
        "User",
        "update",
    )

    assert result.code == "conflict"


@pytest.mark.parametrize(
    "sqlite_code",
    [
        sqlite3.SQLITE_BUSY,
        sqlite3.SQLITE_LOCKED,
    ],
)
def test_sqlite_locking_errors_are_mapped(sqlite_code):
    original = Exception("database is locked")
    original.sqlite_errorcode = sqlite_code

    result = DatabaseErrorMapper.map_database_error(
        _operational_error(original),
        "User",
        "update",
    )

    assert result.code == "conflict"


def test_stale_data_error_is_mapped_to_conflict():
    error = StaleDataError("stale update")

    result = DatabaseErrorMapper.map_database_error(
        error,
        "User",
        "update",
    )

    assert result.code == "conflict"


def test_unknown_integrity_error_defaults_to_conflict():
    result = DatabaseErrorMapper.map_database_error(
        _integrity_error(Exception("unknown integrity error")),
        "User",
        "create",
    )

    assert result.code == "conflict"


def test_data_error_is_mapped_to_service_error():
    error = DataError("statement", {}, Exception("invalid data"))

    result = DatabaseErrorMapper.map_database_error(
        error,
        "User",
        "create",
    )

    assert result.code == "service_error"


def test_unknown_sqlalchemy_error_is_mapped_to_service_error():
    error = SQLAlchemyError("database failure")

    result = DatabaseErrorMapper.map_database_error(
        error,
        "User",
        "create",
    )

    assert result.code == "service_error"
