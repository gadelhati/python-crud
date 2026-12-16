from uuid import UUID, uuid4

import pytest

from app.config import settings
from app.enum.permission_action import EnumPermissionAction
from app.models.role import Role
from app.models.user import User
from app.services.user import ServiceUser

pytestmark = pytest.mark.integration


def _user_payload() -> dict:
    suffix = uuid4().hex
    return {
        "username": f"api_user_{suffix}",
        "email": f"api.user.{suffix}@example.com",
        "password": "SecurePassword123!",
        "name": "API User",
    }


def test_user_creation_hashes_password_and_hides_it(client, auth_headers, db_session) -> None:
    payload = _user_payload()
    created = client.post(f"/api/v{settings.api_version}/user", json=payload, headers=auth_headers)
    assert created.status_code == 201, created.text
    user_id = UUID(created.json()["id"])

    try:
        assert "password" not in created.json()
        stored = db_session.get(User, user_id)
        assert stored is not None
        assert stored.password != payload["password"]
        assert stored.password.startswith("pbkdf2_sha256$")
    finally:
        client.delete(f"/api/v{settings.api_version}/user/{user_id}/hard", headers=auth_headers)


def test_user_soft_delete_restore_and_hard_delete(client, auth_headers) -> None:
    payload = _user_payload()
    created = client.post(f"/api/v{settings.api_version}/user", json=payload, headers=auth_headers)
    assert created.status_code == 201, created.text
    user_id = created.json()["id"]

    soft_delete = client.delete(
        f"/api/v{settings.api_version}/user/{user_id}", headers=auth_headers
    )
    assert soft_delete.status_code == 204
    assert (
        client.get(f"/api/v{settings.api_version}/user/{user_id}", headers=auth_headers).status_code
        == 404
    )

    restored = client.patch(
        f"/api/v{settings.api_version}/user/{user_id}/restore", headers=auth_headers
    )
    assert restored.status_code == 200, restored.text
    assert restored.json()["id"] == user_id

    hard_delete = client.delete(
        f"/api/v{settings.api_version}/user/{user_id}/hard", headers=auth_headers
    )
    assert hard_delete.status_code == 204
    assert (
        client.get(f"/api/v{settings.api_version}/user/{user_id}", headers=auth_headers).status_code
        == 404
    )


def test_duplicate_username_and_email_return_conflict(client, auth_headers) -> None:
    payload = _user_payload()
    created = client.post(f"/api/v{settings.api_version}/user", json=payload, headers=auth_headers)
    assert created.status_code == 201, created.text
    user_id = created.json()["id"]

    try:
        duplicate_username = client.post(
            f"/api/v{settings.api_version}/user",
            json={**payload, "email": f"other.{uuid4().hex}@example.com"},
            headers=auth_headers,
        )
        assert duplicate_username.status_code == 409

        duplicate_email = client.post(
            f"/api/v{settings.api_version}/user",
            json={**payload, "username": f"other_{uuid4().hex}"},
            headers=auth_headers,
        )
        assert duplicate_email.status_code == 409
    finally:
        client.delete(f"/api/v{settings.api_version}/user/{user_id}/hard", headers=auth_headers)


def test_admin_cannot_permanently_delete_own_account(client, auth_headers, db_session) -> None:
    from app.services.token import decode_access_token

    token = auth_headers["Authorization"].removeprefix("Bearer ")
    admin_id = decode_access_token(token)

    response = client.delete(
        f"/api/v{settings.api_version}/user/{admin_id}/hard", headers=auth_headers
    )
    assert response.status_code == 400


def test_last_admin_cannot_remove_own_admin_role_or_soft_delete(
    client, auth_headers, db_session, role_factory
) -> None:
    from app.services.token import decode_access_token

    admin_id = decode_access_token(auth_headers["Authorization"].removeprefix("Bearer "))
    ordinary_role = role_factory(name=f"ordinary_{uuid4().hex}")
    url = f"/api/v{settings.api_version}/user/{admin_id}"
    current = client.get(url, headers=auth_headers)
    assert current.status_code == 200, current.text

    role_update = client.put(
        f"{url}/roles",
        json={"role_ids": [str(ordinary_role.id)], "version_id": current.json()["version_id"]},
        headers=auth_headers,
    )
    assert role_update.status_code == 409

    soft_delete = client.delete(url, headers=auth_headers)
    assert soft_delete.status_code == 409

    stored = db_session.get(User, admin_id)
    assert stored is not None
    assert stored.deleted_at is None
    assert any(role.name == "admin" for role in stored.roles)


def test_admin_can_remove_own_role_when_another_active_admin_remains(
    client, auth_headers, db_session, role_factory, user_factory
) -> None:
    from app.services.token import decode_access_token

    admin_id = decode_access_token(auth_headers["Authorization"].removeprefix("Bearer "))
    admin_role = db_session.query(Role).filter(Role.name == "admin").first()
    assert admin_role is not None
    other_admin = user_factory(roles=[admin_role])
    ordinary_role = role_factory(name=f"ordinary_{uuid4().hex}")
    url = f"/api/v{settings.api_version}/user/{admin_id}"
    current = client.get(url, headers=auth_headers)

    response = client.put(
        f"{url}/roles",
        json={"role_ids": [str(ordinary_role.id)], "version_id": current.json()["version_id"]},
        headers=auth_headers,
    )

    assert response.status_code == 200, response.text
    assert [role["id"] for role in response.json()["roles"]] == [str(ordinary_role.id)]
    assert any(role.name == "admin" for role in other_admin.roles)


def test_manager_can_change_own_roles_and_cannot_deactivate_last_admin(
    client, db_session, user_factory, role_factory, permission_factory
) -> None:
    admin_role = db_session.query(Role).filter(Role.name == "admin").first()
    if admin_role is None:
        admin_role = Role(
            name="admin",
            description="System administrator",
            is_system=True,
        )
        db_session.add(admin_role)
        db_session.flush()
    admin = user_factory(roles=[admin_role])

    update_user = permission_factory(EnumPermissionAction.UPDATE_USER)
    read_user = permission_factory(EnumPermissionAction.READ_USER)
    manager_role = role_factory(
        name=f"manager_{uuid4().hex}",
        permissions=[update_user, read_user],
    )
    reader_role = role_factory(
        name=f"reader_{uuid4().hex}",
        permissions=[read_user],
    )
    manager = user_factory(roles=[manager_role])
    from tests.conftest import authentication_headers

    manager_headers = authentication_headers(client, manager.username, "UserPassword123!")
    manager_profile = client.get(
        f"/api/v{settings.api_version}/user/{manager.id}",
        headers=manager_headers,
    )
    assert manager_profile.status_code == 200, manager_profile.text

    deactivation = client.put(
        f"/api/v{settings.api_version}/user/{admin.id}",
        json={
            "name": admin.username,
            "username": admin.username,
            "email": admin.email,
            "is_active": False,
            "version_id": admin.version_id,
        },
        headers=manager_headers,
    )
    assert deactivation.status_code == 409

    db_session.refresh(admin)
    assert admin.is_active is True

    role_update = client.put(
        f"/api/v{settings.api_version}/user/{manager.id}/roles",
        json={
            "role_ids": [str(reader_role.id)],
            "version_id": manager_profile.json()["version_id"],
        },
        headers=manager_headers,
    )
    assert role_update.status_code == 200, role_update.text
    assert [role["id"] for role in role_update.json()["roles"]] == [str(reader_role.id)]


def test_authenticated_user_can_read_and_update_own_profile_but_not_activation(
    client, user_factory
) -> None:
    from tests.conftest import authentication_headers

    user = user_factory()
    headers = authentication_headers(client, user.username, "UserPassword123!")
    url = f"/api/v{settings.api_version}/user/{user.id}"

    current = client.get(url, headers=headers)
    assert current.status_code == 200, current.text
    assert current.json()["id"] == str(user.id)

    updated = client.put(
        url,
        json={
            "username": user.username,
            "email": user.email,
            "name": "Updated by owner",
            "version_id": current.json()["version_id"],
        },
        headers=headers,
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["name"] == "Updated by owner"

    forbidden_update = client.put(
        url,
        json={
            "username": user.username,
            "email": user.email,
            "name": "Updated by owner",
            "is_active": False,
            "version_id": updated.json()["version_id"],
        },
        headers=headers,
    )
    assert forbidden_update.status_code == 403
    assert client.get(url, headers=headers).json()["is_active"] is True

    protected_field_update = client.put(
        url,
        json={
            "username": user.username,
            "email": user.email,
            "name": "Updated by owner",
            "is_verified": False,
            "version_id": updated.json()["version_id"],
        },
        headers=headers,
    )
    assert protected_field_update.status_code == 422


def test_set_password_increments_auth_version_and_invalidates_tokens(
    client, db_session, user_factory
) -> None:
    user = user_factory(password="OldPassword123!")
    initial_auth_version = user.auth_version

    # Obtain access and refresh tokens before changing the password.
    login = client.post(
        f"/api/v{settings.api_version}/login",
        json={
            "username": user.username,
            "password": "OldPassword123!",
        },
    )
    assert login.status_code == 200, login.text

    access_token = login.json()["access_token"]
    refresh_token = login.json()["refresh_token"]

    # Refresh the ORM instance because login updated last_login
    # through another session and incremented version_id.
    db_session.refresh(user)

    # Change the password through the user service.
    result = ServiceUser(db_session).set_password(
        user.id,
        "NewPassword123!",
    )

    assert result is True

    db_session.refresh(user)
    assert user.auth_version == initial_auth_version + 1

    # The previously issued access token must no longer be accepted.
    response = client.get(
        f"/api/v{settings.api_version}/user/{user.id}",
        headers={"Authorization": f"Bearer {access_token}"},
    )
    assert response.status_code == 401

    # The previously issued refresh token must also be rejected.
    response = client.post(
        f"/api/v{settings.api_version}/login/refresh",
        json={"refresh_token": refresh_token},
    )
    assert response.status_code == 401

    # The new password must work and the old password must fail.
    old_login = client.post(
        f"/api/v{settings.api_version}/login",
        json={
            "username": user.username,
            "password": "OldPassword123!",
        },
    )
    assert old_login.status_code == 401

    new_login = client.post(
        f"/api/v{settings.api_version}/login",
        json={
            "username": user.username,
            "password": "NewPassword123!",
        },
    )
    assert new_login.status_code == 200, new_login.text
