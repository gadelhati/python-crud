"""Fail-closed configuration for the test process.

The default is an isolated SQLite database. PostgreSQL is allowed only for the
dedicated local/CI database named ``app_test``.
Application environment variables are overridden before importing the app.
"""

import os

from sqlalchemy.engine import make_url

TEST_DATABASE_URL = os.environ.get(
    "PYTEST_DATABASE_URL",
    "sqlite:///./db_test.sqlite3",
)

url = make_url(TEST_DATABASE_URL)
backend = url.get_backend_name()

if backend == "sqlite":
    if url.database not in {"./db_test.sqlite3", "db_test.sqlite3"}:
        raise RuntimeError("SQLite tests must use exactly sqlite:///./db_test.sqlite3.")
elif backend == "postgresql":
    if (
        url.database != "app_test"
        or url.host not in {"localhost", "127.0.0.1"}
        or url.port not in {None, 5432}
    ):
        raise RuntimeError("PostgreSQL tests are restricted to localhost database 'app_test'.")
else:
    raise RuntimeError(f"Unsupported test database backend: {backend}")

os.environ["UVICORN_DATABASE_URL"] = TEST_DATABASE_URL
os.environ["UVICORN_JWT_SECRET_KEY"] = "pytest-access-secret-key-only-for-local-tests-2026"
os.environ["UVICORN_JWT_REFRESH_SECRET_KEY"] = "pytest-refresh-secret-key-only-for-local-tests-2026"
