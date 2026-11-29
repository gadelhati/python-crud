"""Test environment configuration.

The test suite always uses an isolated SQLite database.
Application environment variables are overridden before importing the app.
"""

import os

TEST_DATABASE_URL = "sqlite:///./db_test.sqlite3"
backend = "sqlite"

os.environ["UVICORN_DATABASE_URL"] = TEST_DATABASE_URL
os.environ["UVICORN_JWT_SECRET_KEY"] = "pytest-access-secret-key-only-for-local-tests-2026"
os.environ["UVICORN_JWT_REFRESH_SECRET_KEY"] = "pytest-refresh-secret-key-only-for-local-tests-2026"
