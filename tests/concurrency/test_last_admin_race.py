from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.database import SessionLocal, engine
from app.main import app
from app.models.role import Role
from app.models.user import User
from app.services.password import hash_password

pytestmark = pytest.mark.concurrency


@pytest.mark.postgresql
def test_concurrent_role_removal_cannot_remove_all_active_admins(test_database) -> None:
    if engine.dialect.name != "postgresql":
        pytest.skip("Last-administrator race semantics are validated against PostgreSQL.")

    suffix = uuid4().hex
    password = "AdminRacePassword123!"
    usernames = [f"admin_race_{suffix}_{index}" for index in range(2)]

    with SessionLocal() as db:
        admin_role = db.query(Role).filter(Role.name == "admin").first()
        if admin_role is None:
            admin_role = Role(
                name="admin",
                description="System administrator",
                is_system=True,
            )
            db.add(admin_role)
        replacement_role = Role(
            name=f"replacement_{suffix}",
            description="Non-administrator role",
        )
        db.add(replacement_role)
        users = [
            User(
                name=username,
                username=username,
                email=f"{username}@example.com",
                password=hash_password(password),
                is_verified=True,
                roles=[admin_role],
            )
            for username in usernames
        ]
        db.add_all(users)
        db.commit()
        user_ids = [user.id for user in users]
        replacement_role_id = replacement_role.id

    try:
        with TestClient(app) as client:
            tokens = []
            versions = []
            for user_id, username in zip(user_ids, usernames, strict=True):
                response = client.post(
                    f"/api/v{settings.api_version}/login",
                    json={"username": username, "password": password},
                )
                assert response.status_code == 200, response.text
                token = response.json()["access_token"]
                tokens.append(token)
                profile = client.get(
                    f"/api/v{settings.api_version}/user/{user_id}",
                    headers={"Authorization": f"Bearer {token}"},
                )
                assert profile.status_code == 200, profile.text
                versions.append(profile.json()["version_id"])

        barrier = Barrier(2)

        def remove_admin_role(index: int) -> int:
            with TestClient(app) as client:
                barrier.wait(timeout=10)
                response = client.put(
                    f"/api/v{settings.api_version}/user/{user_ids[index]}/roles",
                    json={
                        "role_ids": [str(replacement_role_id)],
                        "version_id": versions[index],
                    },
                    headers={"Authorization": f"Bearer {tokens[index]}"},
                )
                return response.status_code

        with ThreadPoolExecutor(max_workers=2) as pool:
            statuses = list(pool.map(remove_admin_role, range(2)))

        assert sorted(statuses) == [200, 409]
    finally:
        with SessionLocal() as db:
            for user_id in user_ids:
                user = db.get(User, user_id)
                if user is not None:
                    db.delete(user)
            replacement = db.get(Role, replacement_role_id)
            if replacement is not None:
                db.delete(replacement)
            db.commit()
