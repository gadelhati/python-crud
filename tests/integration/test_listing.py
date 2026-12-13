from datetime import UTC, datetime
from uuid import uuid4

import pytest

from app.config import settings
from app.enum.permission_action import EnumPermissionAction
from tests.conftest import authentication_headers

pytestmark = pytest.mark.integration


def test_user_filters_pagination_and_stable_order(client, auth_headers, db_session, user_factory):
    prefix = f"list_{uuid4().hex}"
    first = user_factory(username=f"{prefix}_first")
    second = user_factory(username=f"{prefix}_second")
    inactive = user_factory(username=f"{prefix}_inactive", is_active=False)
    deleted = user_factory(username=f"{prefix}_deleted")
    deleted.deleted_at = datetime.now(UTC)
    db_session.flush()
    url = f"/api/v{settings.api_version}/user"
    params = {"username": prefix.upper(), "is_active": True, "sort_by": "is_verified", "limit": 1}

    page1 = client.get(url, params={**params, "page": 1}, headers=auth_headers)
    page2 = client.get(url, params={**params, "page": 2}, headers=auth_headers)
    assert page1.status_code == page2.status_code == 200
    data1, data2 = page1.json(), page2.json()
    expected = sorted([str(first.id), str(second.id)], reverse=True)
    assert [data1["items"][0]["id"], data2["items"][0]["id"]] == expected
    assert (data1["total"], data1["total_pages"], data1["has_next"]) == (2, 2, True)
    assert (data2["total"], data2["has_prev"], data2["has_next"]) == (2, True, False)
    assert str(inactive.id) not in expected

    ascending = client.get(
        url,
        params={**params, "sort_by": "username", "sort_order": "asc", "limit": 20},
        headers=auth_headers,
    )
    assert [item["id"] for item in ascending.json()["items"]] == [str(first.id), str(second.id)]

    empty = client.get(url, params={"username": f"{prefix}_missing"}, headers=auth_headers)
    assert empty.json()["items"] == []
    assert empty.json()["total"] == 0


def test_text_filter_treats_wildcards_as_literals(client, auth_headers, user_factory):
    prefix = f"wild_{uuid4().hex}"
    user_factory(username=f"{prefix}_match")
    response = client.get(
        f"/api/v{settings.api_version}/user",
        params={"username": f"{prefix}%"},
        headers=auth_headers,
    )
    assert response.status_code == 200
    assert response.json()["total"] == 0


def test_roles_and_permissions_support_filters_and_sorting(
    client, auth_headers, role_factory, permission_factory
):
    prefix = f"role_list_{uuid4().hex}"
    role_factory(name=f"{prefix}_b", is_default=True)
    role_factory(name=f"{prefix}_a", is_default=True)
    role_factory(name=f"{prefix}_c", is_default=False)
    roles = client.get(
        f"/api/v{settings.api_version}/role",
        params={"name": prefix, "is_default": True, "sort_by": "name", "sort_order": "asc"},
        headers=auth_headers,
    )
    assert roles.status_code == 200
    assert roles.json()["total"] == 2
    assert [item["name"] for item in roles.json()["items"]] == [f"{prefix}_a", f"{prefix}_b"]

    permission = permission_factory(EnumPermissionAction.READ_USER)
    permissions = client.get(
        f"/api/v{settings.api_version}/permission",
        params={"action": EnumPermissionAction.READ_USER.value, "sort_by": "action"},
        headers=auth_headers,
    )
    assert permissions.status_code == 200
    assert permissions.json()["total"] == 1
    assert permissions.json()["items"][0]["id"] == str(permission.id)


@pytest.mark.parametrize("entity", ["user", "role", "permission"])
def test_listing_rejects_invalid_sort_and_requires_authorization(client, auth_headers, entity):
    url = f"/api/v{settings.api_version}/{entity}"
    assert client.get(url).status_code == 401
    assert client.get(url, params={"sort_by": "password"}, headers=auth_headers).status_code == 422
    assert (
        client.get(url, params={"sort_order": "sideways"}, headers=auth_headers).status_code == 422
    )
    assert client.get(url, params={"limit": 101}, headers=auth_headers).status_code == 422


@pytest.mark.parametrize("entity", ["user", "role", "permission"])
def test_listing_requires_read_permission(client, user_factory, entity):
    user = user_factory(password="ListAccessPassword123!")
    headers = authentication_headers(client, user.username, "ListAccessPassword123!")
    response = client.get(
        f"/api/v{settings.api_version}/{entity}",
        params={"sort_by": "created_at"},
        headers=headers,
    )
    assert response.status_code == 403
