from uuid import UUID, uuid4

import pytest
from sqlalchemy import select

from app.config import settings
from app.models.audit import UserAudit
from app.models.user import User
from app.services.password import hash_password
from tests.conftest import authentication_headers

pytestmark = pytest.mark.integration


def test_user_changes_are_recorded_in_history(client, auth_headers, db_session) -> None:
    suffix = uuid4().hex
    response = client.post(
        f"/api/v{settings.api_version}/user",
        headers=auth_headers,
        json={
            "name": f"history_{suffix}",
            "username": f"history_{suffix}",
            "email": f"history.{suffix}@example.com",
            "password": "ValidPassword123!",
        },
    )
    assert response.status_code == 201, response.text
    user_id = UUID(response.json()["id"])
    records = db_session.scalars(select(UserAudit).where(UserAudit.user_id == user_id)).all()
    assert len(records) == 1
    assert records[0].entity_audit.operation == "create"
    assert records[0].password is None

    updated = client.put(
        f"/api/v{settings.api_version}/user/{user_id}",
        headers=auth_headers,
        json={
            "username": response.json()["username"],
            "email": response.json()["email"],
            "name": "Changed",
            "version_id": response.json()["version_id"],
        },
    )
    assert updated.status_code == 200, updated.text
    deleted = client.delete(f"/api/v{settings.api_version}/user/{user_id}", headers=auth_headers)
    assert deleted.status_code == 204, deleted.text
    restored = client.patch(
        f"/api/v{settings.api_version}/user/{user_id}/restore", headers=auth_headers
    )
    assert restored.status_code == 200, restored.text
    hard_deleted = client.delete(
        f"/api/v{settings.api_version}/user/{user_id}/hard", headers=auth_headers
    )
    assert hard_deleted.status_code == 204, hard_deleted.text

    history = client.get(
        f"/api/v{settings.api_version}/user/audit/{user_id}/history", headers=auth_headers
    )
    assert history.status_code == 200, history.text
    events = history.json()["items"]
    assert {item["event"]["operation"] for item in events} >= {
        "create",
        "update",
        "soft_delete",
        "restore",
        "hard_delete",
    }
    assert all(item["event"]["actor_id"] is not None for item in events)
    assert all("password" not in item for item in events)
    assert len({item["version_id"] for item in events}) == len(events)


def test_role_assignments_are_historical_and_survive_deletion(
    client, auth_headers, role_factory
) -> None:
    first = role_factory()
    second = role_factory()
    suffix = uuid4().hex
    response = client.post(
        f"/api/v{settings.api_version}/user",
        headers=auth_headers,
        json={
            "name": f"relations_{suffix}",
            "username": f"relations_{suffix}",
            "email": f"relations.{suffix}@example.com",
            "password": "ValidPassword123!",
            "role_ids": [str(first.id)],
        },
    )
    assert response.status_code == 201, response.text
    user_id = response.json()["id"]
    updated = client.put(
        f"/api/v{settings.api_version}/user/{user_id}/roles",
        headers=auth_headers,
        json={"role_ids": [str(second.id)], "version_id": response.json()["version_id"]},
    )
    assert updated.status_code == 200, updated.text
    deleted = client.delete(
        f"/api/v{settings.api_version}/user/{user_id}/hard", headers=auth_headers
    )
    assert deleted.status_code == 204, deleted.text
    history = client.get(
        f"/api/v{settings.api_version}/user/audit/{user_id}/roles/history",
        headers=auth_headers,
    )
    assert history.status_code == 200, history.text
    events = {(item["role_id"], item["event"]["operation"]) for item in history.json()["items"]}
    assert events == {
        (str(first.id), "assign"),
        (str(first.id), "remove"),
        (str(second.id), "assign"),
        (str(second.id), "remove"),
    }


def test_audit_entries_roll_back_with_changes(db_session) -> None:
    suffix = uuid4().hex
    user = User(
        username=f"rollback_{suffix}",
        email=f"rollback.{suffix}@example.com",
        password=hash_password("ValidPassword123!"),
    )
    db_session.add(user)
    db_session.flush()
    user_id = user.id
    db_session.flush()
    db_session.rollback()
    assert not db_session.scalars(select(UserAudit).where(UserAudit.user_id == user_id)).all()


def test_role_and_permission_histories(client, auth_headers, db_session, role_factory) -> None:
    from app.enum.permission_action import EnumPermissionAction
    from app.models.permission import Permission

    permission = (
        db_session.query(Permission).filter_by(action=EnumPermissionAction.READ_USER).first()
    )
    assert permission is not None
    role = role_factory(permissions=[permission])
    db_session.flush()
    role_id, permission_id = role.id, permission.id

    response = client.get(
        f"/api/v{settings.api_version}/role/audit/{role_id}/history", headers=auth_headers
    )
    assert response.status_code == 200, response.text
    assert any(item["event"]["operation"] == "create" for item in response.json()["items"])

    response = client.get(
        f"/api/v{settings.api_version}/permission/audit/{permission_id}/history",
        headers=auth_headers,
    )
    assert response.status_code == 200, response.text
    assert any(item["permission_id"] == str(permission_id) for item in response.json()["items"])
    assert any(item["resource"] == "user" for item in response.json()["items"])

    deleted = client.delete(
        f"/api/v{settings.api_version}/role/{role_id}/hard", headers=auth_headers
    )
    assert deleted.status_code == 204, deleted.text
    response = client.get(
        f"/api/v{settings.api_version}/role/audit/{role_id}/permissions/history",
        headers=auth_headers,
    )
    assert response.status_code == 200, response.text
    events = {
        (item["permission_id"], item["event"]["operation"]) for item in response.json()["items"]
    }
    assert (str(permission_id), "assign") in events
    assert (str(permission_id), "remove") in events


def test_audit_endpoints_are_admin_only(client, auth_headers, db_session) -> None:
    suffix = uuid4().hex
    regular = User(
        name=f"audit_regular_{suffix}",
        username=f"audit_regular_{suffix}",
        email=f"audit.regular.{suffix}@example.com",
        password=hash_password("RegularPassword123!"),
        is_verified=True,
    )
    db_session.add(regular)
    db_session.flush()
    regular_headers = authentication_headers(
        client,
        regular.username,
        "RegularPassword123!",
    )

    for endpoint in (
        f"/api/v{settings.api_version}/user/audit",
        f"/api/v{settings.api_version}/role/audit",
        f"/api/v{settings.api_version}/permission/audit",
    ):
        assert client.get(endpoint, headers=regular_headers).status_code == 403
        response = client.get(endpoint, headers=auth_headers)
        assert response.status_code == 200, response.text
        assert isinstance(response.json()["items"], list)

    for endpoint in (
        f"/api/v{settings.api_version}/user/audit/{regular.id}/history",
        f"/api/v{settings.api_version}/user/audit/{regular.id}/roles/history",
        f"/api/v{settings.api_version}/role/audit/{regular.id}/history",
        f"/api/v{settings.api_version}/role/audit/{regular.id}/permissions/history",
        f"/api/v{settings.api_version}/permission/audit/{regular.id}/history",
    ):
        assert client.get(endpoint, headers=regular_headers).status_code == 403


def test_soft_deleted_user_remains_visible_in_audit(client, auth_headers) -> None:
    suffix = uuid4().hex
    payload = {
        "username": f"audit_target_{suffix}",
        "email": f"audit.target.{suffix}@example.com",
        "password": "AuditPassword123!",
        "name": "Audit Target",
    }
    created = client.post(f"/api/v{settings.api_version}/user", json=payload, headers=auth_headers)
    assert created.status_code == 201, created.text
    user_id = created.json()["id"]

    try:
        assert (
            client.delete(
                f"/api/v{settings.api_version}/user/{user_id}", headers=auth_headers
            ).status_code
            == 204
        )
        audit = client.get(
            f"/api/v{settings.api_version}/user/audit/{user_id}", headers=auth_headers
        )
        assert audit.status_code == 200, audit.text
        assert audit.json()["deleted_at"] is not None
        assert audit.json()["deleted_by"] is not None
        assert audit.json()["created_by"] is not None
    finally:
        client.delete(f"/api/v{settings.api_version}/user/{user_id}/hard", headers=auth_headers)
