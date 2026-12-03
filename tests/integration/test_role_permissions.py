from app.config import settings


def test_update_role_permissions_requires_version(
    client,
    auth_headers,
    role_factory,
):
    target_role = role_factory()

    response = client.patch(
        f"/api/v{settings.api_version}/role/{target_role.id}/permissions",
        json={"permission_ids": []},
        headers=auth_headers,
    )

    assert response.status_code == 422


def test_update_role_permissions_with_current_version(
    client,
    auth_headers,
    role_factory,
    permission_factory,
):
    from app.enum.permission_action import EnumPermissionAction

    permission = permission_factory(EnumPermissionAction.READ_USER)
    target_role = role_factory()

    response = client.patch(
        f"/api/v{settings.api_version}/role/{target_role.id}/permissions",
        json={
            "permission_ids": [str(permission.id)],
            "version_id": target_role.version_id,
        },
        headers=auth_headers,
    )

    assert response.status_code == 200, response.text

    data = response.json()
    assert data["version_id"] > target_role.version_id
    assert str(permission.id) in {item["id"] for item in data["permissions"]}


def test_update_role_permissions_rejects_stale_version(
    client,
    auth_headers,
    role_factory,
    permission_factory,
):
    from app.enum.permission_action import EnumPermissionAction

    permission = permission_factory(EnumPermissionAction.READ_USER)
    target_role = role_factory()
    original_version = target_role.version_id

    first_response = client.patch(
        f"/api/v{settings.api_version}/role/{target_role.id}/permissions",
        json={
            "permission_ids": [str(permission.id)],
            "version_id": original_version,
        },
        headers=auth_headers,
    )

    assert first_response.status_code == 200, first_response.text

    stale_response = client.patch(
        f"/api/v{settings.api_version}/role/{target_role.id}/permissions",
        json={
            "permission_ids": [],
            "version_id": original_version,
        },
        headers=auth_headers,
    )

    assert stale_response.status_code == 409
