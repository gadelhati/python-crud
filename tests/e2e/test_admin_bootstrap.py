from urllib.parse import parse_qs, urlsplit

import pytest

from app.config import settings
from app.models.system_state import SystemState

pytestmark = pytest.mark.e2e


def test_first_admin_bootstrap_is_one_time_operation(
    client,
    db_session,
    monkeypatch,
) -> None:
    # Arrange: ensure the bootstrap is available.
    state = db_session.get(SystemState, 1)

    if state is None:
        state = SystemState(
            id=1,
            bootstrap_completed=False,
        )
        db_session.add(state)
    else:
        state.bootstrap_completed = False

    db_session.flush()

    payload = {
        "username": "first_admin_e2e",
        "email": "first.admin.e2e@example.com",
        "password": "FirstAdminPassword123!",
        "first_name": "First",
        "last_name": "Administrator",
    }

    # Act: perform the first bootstrap request.
    first = client.post(
        f"/api/v{settings.api_version}/admin/init/create-first-user",
        json=payload,
    )

    # Assert: the first request must create the administrator.
    assert first.status_code == 201, first.text
    assert any(role["name"] == "admin" for role in first.json()["roles"])

    base = f"/api/v{settings.api_version}"
    assert client.post(f"{base}/login", json=payload).status_code == 401
    sent = []
    monkeypatch.setattr(settings, "email_confirmation_url", "https://example.com/confirm")
    monkeypatch.setattr(settings, "smtp_host", "smtp.example.com")
    monkeypatch.setattr(settings, "smtp_from", "noreply@example.com")
    monkeypatch.setattr(
        "app.services.email_verification.send_confirmation_email",
        lambda email, url: sent.append(parse_qs(urlsplit(url).query)["token"][0]),
    )
    assert (
        client.post(
            f"{base}/registration/confirmation/request", json={"email": payload["email"]}
        ).status_code
        == 202
    )
    assert (
        client.post(
            f"{base}/registration/confirmation/confirm", json={"token": sent[0]}
        ).status_code
        == 204
    )
    login = client.post(f"{base}/login", json=payload)
    assert login.status_code == 200
    assert (
        client.get(
            f"{base}/user/audit",
            headers={"Authorization": f"Bearer {login.json()['access_token']}"},
        ).status_code
        == 200
    )

    # Act: attempt a second bootstrap request.
    second = client.post(
        f"/api/v{settings.api_version}/admin/init/create-first-user",
        json=payload,
    )

    # Assert: subsequent bootstrap requests must be rejected.
    assert second.status_code == 409

    # Assert: reload the state after the HTTP requests.
    db_session.refresh(state)
    assert state.bootstrap_completed is True
