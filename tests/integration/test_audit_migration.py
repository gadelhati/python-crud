import os
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest
from sqlalchemy.engine import URL

pytestmark = pytest.mark.integration


def test_existing_history_survives_migration_and_hard_deletion(tmp_path: Path) -> None:
    root = Path(__file__).resolve().parents[2]
    database = tmp_path / "migration.sqlite3"
    env = os.environ.copy()
    env.update(
        UVICORN_DATABASE_URL=str(URL.create("sqlite", database=str(database))),
        UVICORN_JWT_SECRET_KEY="test-access-secret-for-isolated-migration",
        UVICORN_JWT_REFRESH_SECRET_KEY="test-refresh-secret-for-isolated-migration",
    )

    def migrate(*arguments: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, "-m", "alembic", "-c", str(root / "alembic.ini"), *arguments],
            cwd=tmp_path,
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )

    previous = migrate("upgrade", "2748f0da1089")
    assert previous.returncode == 0, previous.stderr
    with sqlite3.connect(database) as db:
        db.execute("PRAGMA foreign_keys=ON")
        db.execute(
            "INSERT INTO roles (id, name, version_id) VALUES (?, ?, ?)",
            ("1" * 32, "legacy", 1),
        )
        db.execute(
            "INSERT INTO role_aud (id, role_id, version_id, name) VALUES (?, ?, ?, ?)",
            ("2" * 32, "1" * 32, "3" * 32, "legacy"),
        )
        db.execute(
            "INSERT INTO role_aud (id, role_id, version_id, name) VALUES (?, ?, ?, ?)",
            ("4" * 32, "1" * 32, "3" * 32, "duplicate"),
        )

    duplicate = migrate("upgrade", "head")
    assert duplicate.returncode != 0
    assert "duplicate version_id values exist" in duplicate.stderr
    with sqlite3.connect(database) as db:
        assert (
            db.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table' AND name = 'entity_aud'"
            ).fetchone()
            is None
        )
        db.execute("DELETE FROM role_aud WHERE name = 'duplicate'")

    upgraded = migrate("upgrade", "head")
    assert upgraded.returncode == 0, upgraded.stderr
    with sqlite3.connect(database) as db:
        db.execute("PRAGMA foreign_keys=ON")
        record = db.execute(
            "SELECT a.name, e.revision_id, e.operation FROM role_aud a "
            "JOIN entity_aud e ON e.id = a.id"
        ).fetchone()
        assert record == ("legacy", "3" * 32, "snapshot")
        db.execute("DELETE FROM roles WHERE name = 'legacy'")
        assert db.execute("SELECT COUNT(*) FROM role_aud").fetchone()[0] == 1
        assert not db.execute("PRAGMA foreign_key_check").fetchall()

    downgrade = migrate("downgrade", "2748f0da1089")
    assert downgrade.returncode != 0
    assert "historical records refer to permanently deleted entities" in downgrade.stderr
