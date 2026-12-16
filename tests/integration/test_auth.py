from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from app.config import settings
from app.models.user import User
from app.services.password import hash_password

pytestmark = pytest.mark.integration


@pytest.mark.parametrize("identifier", ["username", "email"])
def test_login_accepts_username_or_email_and_updates_last_login(
    client, db_session, user_factory, identifier
) -> None:
    target = user_factory(password="CorrectPassword123!")
    assert target.last_login is None
    response = client.post(
        f"/api/v{settings.api_version}/login",
        json={"username": getattr(target, identifier), "password": "CorrectPassword123!"},
    )
    assert response.status_code == 200
    assert response.json()["access_token"]
    assert response.json()["refresh_token"]
    db_session.refresh(target)
    assert target.last_login is not None


def test_login_rejects_unverified_user(client, user_factory) -> None:
    target = user_factory(password="CorrectPassword123!", is_verified=False)
    response = client.post(
        f"/api/v{settings.api_version}/login",
        json={"username": target.email, "password": "CorrectPassword123!"},
    )
    assert response.status_code == 401


def test_login_lockout_unlock_and_refresh_rotation(client, auth_headers, user_factory) -> None:
    target = user_factory(password="CorrectPassword123!")

    for _ in range(5):
        failed = client.post(
            f"/api/v{settings.api_version}/login",
            json={"username": target.username, "password": "WrongPassword123!"},
        )
        assert failed.status_code == 401

    locked = client.post(
        f"/api/v{settings.api_version}/login",
        json={"username": target.username, "password": "CorrectPassword123!"},
    )
    assert locked.status_code == 401

    # Administrative unlock is covered through the public endpoint.
    security = client.get(
        f"/api/v{settings.api_version}/user/{target.id}/security", headers=auth_headers
    )
    assert security.status_code == 200
    assert security.json()["is_locked"] is True
    assert security.json()["failed_attempts"] == 5

    unlock = client.patch(
        f"/api/v{settings.api_version}/user/{target.id}/unlock", headers=auth_headers
    )
    assert unlock.status_code == 204

    login = client.post(
        f"/api/v{settings.api_version}/login",
        json={"username": target.username, "password": "CorrectPassword123!"},
    )
    assert login.status_code == 200
    old_refresh = login.json()["refresh_token"]

    rotated = client.post(
        f"/api/v{settings.api_version}/login/refresh", json={"refresh_token": old_refresh}
    )
    assert rotated.status_code == 200
    new_refresh = rotated.json()["refresh_token"]
    assert new_refresh != old_refresh

    replay = client.post(
        f"/api/v{settings.api_version}/login/refresh", json={"refresh_token": old_refresh}
    )
    assert replay.status_code == 401

    logout = client.post(
        f"/api/v{settings.api_version}/login/logout",
        json={"refresh_token": new_refresh},
        headers={"Authorization": f"Bearer {rotated.json()['access_token']}"},
    )
    assert logout.status_code == 204

    protected = client.get(
        f"/api/v{settings.api_version}/user/{target.id}/security",
        headers={"Authorization": f"Bearer {rotated.json()['access_token']}"},
    )
    assert protected.status_code == 401

    assert (
        client.post(
            f"/api/v{settings.api_version}/login/refresh",
            json={"refresh_token": new_refresh},
        ).status_code
        == 401
    )


def test_login_rejects_inactive_user(client, db_session) -> None:
    user = User(
        username=f"inactive_{uuid4().hex}",
        email=f"inactive.{uuid4().hex}@example.com",
        password=hash_password("CorrectPassword123!"),
        is_active=False,
    )
    db_session.add(user)
    db_session.flush()

    response = client.post(
        f"/api/v{settings.api_version}/login",
        json={"username": user.username, "password": "CorrectPassword123!"},
    )
    assert response.status_code == 401


def test_login_does_not_extend_active_lockout(client, db_session, user_factory) -> None:
    target = user_factory(password="CorrectPassword123!")

    # Trigger the account lockout.
    for _ in range(5):
        response = client.post(
            f"/api/v{settings.api_version}/login",
            json={
                "username": target.username,
                "password": "WrongPassword123!",
            },
        )
        assert response.status_code == 401

    db_session.refresh(target)
    original_locked_until = target.locked_until

    assert target.failed_login_attempts == 5
    assert original_locked_until is not None

    # Repeated attempts must not extend the active lockout.
    for password in ("WrongPassword123!", "CorrectPassword123!"):
        response = client.post(
            f"/api/v{settings.api_version}/login",
            json={"username": target.username, "password": password},
        )
        assert response.status_code == 401

    db_session.refresh(target)

    assert target.failed_login_attempts == 5
    assert target.locked_until == original_locked_until


def test_login_resets_expired_lockout_before_counting_attempt(
    client, db_session, user_factory
) -> None:
    target = user_factory(password="CorrectPassword123!")

    target.failed_login_attempts = 5
    target.locked_until = datetime.now(UTC) - timedelta(minutes=1)
    db_session.flush()

    response = client.post(
        f"/api/v{settings.api_version}/login",
        json={
            "username": target.username,
            "password": "WrongPassword123!",
        },
    )

    assert response.status_code == 401

    db_session.refresh(target)

    assert target.failed_login_attempts == 1
    assert target.locked_until is None


def test_authenticated_user_can_change_password_and_invalidates_sessions(
    client, db_session, user_factory
) -> None:
    user = user_factory(password="CurrentPassword123!")
    login = client.post(
        f"/api/v{settings.api_version}/login",
        json={"username": user.username, "password": "CurrentPassword123!"},
    )
    assert login.status_code == 200
    access_token = login.json()["access_token"]
    refresh_token = login.json()["refresh_token"]

    response = client.post(
        f"/api/v{settings.api_version}/login/password/change",
        json={
            "current_password": "CurrentPassword123!",
            "new_password": "ReplacementPassword123!",
        },
        headers={"Authorization": f"Bearer {access_token}"},
    )

    assert response.status_code == 204
    db_session.refresh(user)
    assert user.auth_version == 1

    assert (
        client.get(
            f"/api/v{settings.api_version}/user/{user.id}",
            headers={"Authorization": f"Bearer {access_token}"},
        ).status_code
        == 401
    )
    assert (
        client.post(
            f"/api/v{settings.api_version}/login/refresh",
            json={"refresh_token": refresh_token},
        ).status_code
        == 401
    )
    assert (
        client.post(
            f"/api/v{settings.api_version}/login",
            json={"username": user.username, "password": "CurrentPassword123!"},
        ).status_code
        == 401
    )
    assert (
        client.post(
            f"/api/v{settings.api_version}/login",
            json={"username": user.username, "password": "ReplacementPassword123!"},
        ).status_code
        == 200
    )


def test_change_password_requires_authentication_and_current_password(client, user_factory) -> None:
    user = user_factory(password="CurrentPassword123!")
    url = f"/api/v{settings.api_version}/login/password/change"

    unauthenticated = client.post(
        url,
        json={
            "current_password": "CurrentPassword123!",
            "new_password": "ReplacementPassword123!",
        },
    )
    assert unauthenticated.status_code == 401

    login = client.post(
        f"/api/v{settings.api_version}/login",
        json={"username": user.username, "password": "CurrentPassword123!"},
    )
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    incorrect_current_password = client.post(
        url,
        json={
            "current_password": "NotTheCurrentPassword!",
            "new_password": "ReplacementPassword123!",
        },
        headers=headers,
    )

    assert incorrect_current_password.status_code == 401
    assert (
        client.post(
            f"/api/v{settings.api_version}/login",
            json={"username": user.username, "password": "CurrentPassword123!"},
        ).status_code
        == 200
    )


def test_change_password_rejects_new_password_outside_policy(client, user_factory) -> None:
    user = user_factory(password="CurrentPassword123!")
    login = client.post(
        f"/api/v{settings.api_version}/login",
        json={"username": user.username, "password": "CurrentPassword123!"},
    )

    response = client.post(
        f"/api/v{settings.api_version}/login/password/change",
        json={
            "current_password": "CurrentPassword123!",
            "new_password": "short",
        },
        headers={"Authorization": f"Bearer {login.json()['access_token']}"},
    )

    assert response.status_code == 422
