from uuid import UUID, uuid4

import pytest
from sqlalchemy import select

from app.config import settings
from app.models.item_audit import ItemAudit
from app.models.role import Role

pytestmark = pytest.mark.integration


def test_item_custody_workflow_inherits_role_permissions(
    client,
    db_session,
    user_factory,
    auth_headers,
):
    base = f"/api/v{settings.api_version}"
    roles = {
        role.name: role
        for role in db_session.scalars(
            select(Role).where(Role.name.in_(["viewer", "operator", "verifier", "reviewer"]))
        )
    }

    def login(role_name: str) -> dict[str, str]:
        suffix = uuid4().hex
        user = user_factory(
            username=f"{role_name}_{suffix}",
            email=f"{role_name}.{suffix}@example.com",
            roles=[roles[role_name]],
        )
        response = client.post(
            f"{base}/login",
            json={"username": user.username, "password": "UserPassword123!"},
        )
        assert response.status_code == 200, response.text
        return {"Authorization": f"Bearer {response.json()['access_token']}"}

    operator_headers = login("operator")
    verifier_headers = login("verifier")
    reviewer_headers = login("reviewer")
    viewer_headers = login("viewer")

    created = client.post(
        f"{base}/item",
        json={"name": "  Evidence package  "},
        headers=operator_headers,
    )
    assert created.status_code == 201, created.text
    item_data = created.json()
    assert item_data["name"] == "Evidence package"
    assert item_data["status"] == "draft"

    skipped = client.post(
        f"{base}/item/{item_data['id']}/review",
        json={"version_id": item_data["version_id"]},
        headers=reviewer_headers,
    )
    assert skipped.status_code == 400

    done = client.post(
        f"{base}/item/{item_data['id']}/done",
        json={"version_id": item_data["version_id"]},
        headers=operator_headers,
    )
    assert done.status_code == 200, done.text
    assert done.json()["status"] == "done"

    stale = client.post(
        f"{base}/item/{item_data['id']}/verify",
        json={"version_id": item_data["version_id"]},
        headers=verifier_headers,
    )
    assert stale.status_code == 409

    denied = client.post(
        f"{base}/item/{item_data['id']}/verify",
        json={"version_id": done.json()["version_id"]},
        headers=viewer_headers,
    )
    assert denied.status_code == 403

    verified = client.post(
        f"{base}/item/{item_data['id']}/verify",
        json={"version_id": done.json()["version_id"]},
        headers=verifier_headers,
    )
    assert verified.status_code == 200, verified.text
    assert verified.json()["status"] == "verified"

    reviewed = client.post(
        f"{base}/item/{item_data['id']}/review",
        json={"version_id": verified.json()["version_id"]},
        headers=reviewer_headers,
    )
    assert reviewed.status_code == 200, reviewed.text
    assert reviewed.json()["status"] == "reviewed"

    immutable = client.put(
        f"{base}/item/{item_data['id']}",
        json={"name": "Changed", "version_id": reviewed.json()["version_id"]},
        headers=reviewer_headers,
    )
    assert immutable.status_code == 400

    history = client.get(
        f"{base}/item/audit/{item_data['id']}/history",
        headers=auth_headers,
    )
    assert history.status_code == 200, history.text
    assert [row["event"]["operation"] for row in reversed(history.json()["items"])] == [
        "create",
        "done",
        "verified",
        "reviewed",
    ]
    assert (
        db_session.scalar(select(ItemAudit).where(ItemAudit.item_id == UUID(item_data["id"])))
        is not None
    )
