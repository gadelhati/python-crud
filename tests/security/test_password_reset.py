"""Security tests for the password reset workflow."""

from datetime import UTC, datetime, timedelta
from urllib.parse import parse_qs, urlsplit
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.config import settings
from app.models.password_reset_token import PasswordResetToken
from app.services.base import ServiceError
from app.services.password import hash_password, verify_password
from app.services.password_reset import ServicePasswordReset


def test_admin_initiates_reset_without_access_to_password(
    client, auth_headers, db_session, user_factory, monkeypatch
) -> None:
    target = user_factory()
    captured = []
    monkeypatch.setattr(settings, "password_reset_url", "https://example.com/password-reset")
    monkeypatch.setattr(
        "app.services.password_reset.send_password_reset_email",
        lambda email, url: captured.append((email, url)),
    )
    base = f"/api/v{settings.api_version}"
    login = client.post(
        f"{base}/login", json={"username": target.username, "password": "UserPassword123!"}
    )
    assert login.status_code == 200
    access = login.json()["access_token"]
    refresh = login.json()["refresh_token"]

    initiated = client.post(f"{base}/user/{target.id}/password-reset", headers=auth_headers)
    assert initiated.status_code == 202
    assert set(initiated.json()) == {"message"}
    assert len(captured) == 1
    assert captured[0][0] == target.email
    token = parse_qs(urlsplit(captured[0][1]).query)["token"][0]
    assert token not in initiated.text
    db_session.refresh(target)
    assert verify_password("UserPassword123!", target.password)
    confirmed = client.post(
        f"{base}/login/password-reset/confirm",
        json={"token": token, "new_password": "NewPassword456!"},
    )
    assert confirmed.status_code == 204
    db_session.refresh(target)
    assert verify_password("NewPassword456!", target.password)
    assert (
        client.get(
            f"{base}/user/{target.id}", headers={"Authorization": f"Bearer {access}"}
        ).status_code
        == 401
    )
    assert client.post(f"{base}/login/refresh", json={"refresh_token": refresh}).status_code == 401
    assert (
        client.post(
            f"{base}/login/password-reset/confirm",
            json={"token": token, "new_password": "AnotherPassword789!"},
        ).status_code
        == 401
    )


def test_admin_reset_rejects_non_admin_and_handles_ineligible_accounts(
    client, auth_headers, user_factory, monkeypatch
) -> None:
    active = user_factory()
    inactive = user_factory(is_active=False)
    actor = user_factory()
    captured = []
    monkeypatch.setattr(settings, "password_reset_url", "https://example.com/password-reset")
    monkeypatch.setattr(
        "app.services.password_reset.send_password_reset_email",
        lambda email, url: captured.append((email, url)),
    )
    base = f"/api/v{settings.api_version}"
    login = client.post(
        f"{base}/login", json={"username": actor.username, "password": "UserPassword123!"}
    )
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    assert client.post(f"{base}/user/{active.id}/password-reset").status_code == 401
    assert (
        client.post(f"{base}/user/{active.id}/password-reset", headers=headers).status_code == 403
    )
    inactive_response = client.post(
        f"{base}/user/{inactive.id}/password-reset", headers=auth_headers
    )
    missing_response = client.post(f"{base}/user/{uuid4()}/password-reset", headers=auth_headers)
    assert inactive_response.status_code == missing_response.status_code == 202
    assert inactive_response.json() == missing_response.json()
    assert captured == []


def test_password_reset_link_is_invalid_after_email_change(
    client, auth_headers, db_session, user_factory, monkeypatch
) -> None:
    target = user_factory()
    captured = []
    monkeypatch.setattr(settings, "password_reset_url", "https://example.com/password-reset")
    monkeypatch.setattr(
        "app.services.password_reset.send_password_reset_email",
        lambda email, url: captured.append(url),
    )
    base = f"/api/v{settings.api_version}"
    assert (
        client.post(f"{base}/user/{target.id}/password-reset", headers=auth_headers).status_code
        == 202
    )
    token = parse_qs(urlsplit(captured[0]).query)["token"][0]
    db_session.refresh(target)
    updated = client.put(
        f"{base}/user/{target.id}",
        headers=auth_headers,
        json={
            "username": target.username,
            "email": f"new.{uuid4().hex}@example.com",
            "first_name": target.first_name,
            "last_name": target.last_name,
            "version_id": target.version_id,
        },
    )
    assert updated.status_code == 200
    assert (
        client.post(
            f"{base}/login/password-reset/confirm",
            json={"token": token, "new_password": "NewPassword456!"},
        ).status_code
        == 401
    )


def test_expired_password_reset_token_is_rejected(client, db_session, user_factory) -> None:
    target = user_factory()
    db_session.add(
        PasswordResetToken(
            user_id=target.id,
            token_hash=ServicePasswordReset._hash_token("expired-token"),
            expires_at=datetime.now(UTC) - timedelta(seconds=1),
        )
    )
    db_session.flush()
    response = client.post(
        f"/api/v{settings.api_version}/login/password-reset/confirm",
        json={"token": "expired-token", "new_password": "NewPassword456!"},
    )
    assert response.status_code == 401


def test_password_reset_request_returns_generic_response(
    client: TestClient,
    user_factory,
    monkeypatch,
) -> None:
    """Registered and unregistered emails receive the same public response."""

    user = user_factory()
    sent_emails: list[tuple[str, str]] = []

    monkeypatch.setattr(
        "app.services.password_reset.send_password_reset_email",
        lambda recipient, reset_url: sent_emails.append((recipient, reset_url)),
    )
    monkeypatch.setattr(
        settings,
        "password_reset_url",
        "https://frontend.example.com/password-reset",
    )

    registered = client.post(
        f"/api/v{settings.api_version}/login/password-reset/request",
        json={"email": user.email},
    )
    unregistered = client.post(
        f"/api/v{settings.api_version}/login/password-reset/request",
        json={"email": "unknown@example.com"},
    )

    assert registered.status_code == 202
    assert unregistered.status_code == 202
    assert registered.json() == unregistered.json()
    assert len(sent_emails) == 1
    assert sent_emails[0][0] == user.email


def test_password_reset_changes_password_and_invalidates_old_tokens(
    client: TestClient,
    db_session: Session,
    user_factory,
    monkeypatch,
) -> None:
    """A successful reset changes the password and invalidates old sessions."""

    user = user_factory()
    old_password = "UserPassword123!"
    new_password = "NewPassword456!"

    user.password = hash_password(old_password)
    db_session.flush()

    monkeypatch.setattr(
        settings,
        "password_reset_url",
        "https://frontend.example.com/password-reset",
    )

    captured: dict[str, str] = {}

    def fake_send_email(recipient: str, reset_url: str) -> None:
        captured["recipient"] = recipient
        captured["url"] = reset_url

    monkeypatch.setattr(
        "app.services.password_reset.send_password_reset_email",
        fake_send_email,
    )

    login_response = client.post(
        f"/api/v{settings.api_version}/login",
        json={
            "username": user.username,
            "password": old_password,
        },
    )

    assert login_response.status_code == 200

    old_access_token = login_response.json()["access_token"]
    old_refresh_token = login_response.json()["refresh_token"]

    request_response = client.post(
        f"/api/v{settings.api_version}/login/password-reset/request",
        json={"email": user.email},
    )

    assert request_response.status_code == 202
    assert captured["recipient"] == user.email

    query = parse_qs(urlsplit(captured["url"]).query)
    reset_token = query["token"][0]

    confirm_response = client.post(
        f"/api/v{settings.api_version}/login/password-reset/confirm",
        json={
            "token": reset_token,
            "new_password": new_password,
        },
    )

    assert confirm_response.status_code == 204

    db_session.refresh(user)

    assert verify_password(new_password, user.password)
    assert user.auth_version == 1

    refresh_response = client.post(
        f"/api/v{settings.api_version}/login/refresh",
        json={"refresh_token": old_refresh_token},
    )

    assert refresh_response.status_code == 401

    access_response = client.get(
        f"/api/v{settings.api_version}/user",
        headers={"Authorization": f"Bearer {old_access_token}"},
    )

    assert access_response.status_code == 401


def test_password_reset_token_can_only_be_used_once(
    client: TestClient,
    user_factory,
    monkeypatch,
) -> None:
    """A consumed reset token must be rejected."""

    user = user_factory()

    monkeypatch.setattr(
        settings,
        "password_reset_url",
        "https://frontend.example.com/password-reset",
    )

    captured: dict[str, str] = {}

    def fake_send_email(recipient: str, reset_url: str) -> None:
        captured["url"] = reset_url

    monkeypatch.setattr(
        "app.services.password_reset.send_password_reset_email",
        fake_send_email,
    )

    request_response = client.post(
        f"/api/v{settings.api_version}/login/password-reset/request",
        json={"email": user.email},
    )

    assert request_response.status_code == 202

    reset_token = parse_qs(urlsplit(captured["url"]).query)["token"][0]

    first_response = client.post(
        f"/api/v{settings.api_version}/login/password-reset/confirm",
        json={
            "token": reset_token,
            "new_password": "NewPassword456!",
        },
    )

    second_response = client.post(
        f"/api/v{settings.api_version}/login/password-reset/confirm",
        json={
            "token": reset_token,
            "new_password": "AnotherPassword789!",
        },
    )

    assert first_response.status_code == 204
    assert second_response.status_code == 401


def test_password_reset_invalid_token_is_rejected(client: TestClient) -> None:
    """An unknown token must be rejected."""

    response = client.post(
        f"/api/v{settings.api_version}/login/password-reset/confirm",
        json={
            "token": "invalid-token",
            "new_password": "NewPassword456!",
        },
    )

    assert response.status_code == 401


def test_password_reset_email_failure_does_not_reveal_account(
    client: TestClient,
    user_factory,
    monkeypatch,
) -> None:
    """SMTP errors are logged without changing the generic HTTP response."""

    user = user_factory()

    monkeypatch.setattr(
        settings,
        "password_reset_url",
        "https://frontend.example.com/password-reset",
    )

    def fail_sending_email(recipient: str, reset_url: str) -> None:
        raise RuntimeError("SMTP unavailable")

    monkeypatch.setattr(
        "app.services.password_reset.send_password_reset_email",
        fail_sending_email,
    )

    response = client.post(
        f"/api/v{settings.api_version}/login/password-reset/request",
        json={"email": user.email},
    )

    assert response.status_code == 202
    assert "registered" in response.json()["message"].lower()


def test_password_reset_unknown_email_does_not_send_email(
    client: TestClient,
    monkeypatch,
) -> None:
    """Unknown addresses must not trigger email delivery."""

    sent_emails: list[tuple[str, str]] = []

    monkeypatch.setattr(
        "app.services.password_reset.send_password_reset_email",
        lambda recipient, reset_url: sent_emails.append((recipient, reset_url)),
    )

    response = client.post(
        f"/api/v{settings.api_version}/login/password-reset/request",
        json={"email": "unknown@example.com"},
    )

    assert response.status_code == 202
    assert sent_emails == []


def test_build_reset_url_requires_configuration(monkeypatch) -> None:
    monkeypatch.setattr(settings, "password_reset_url", None)

    with pytest.raises(
        RuntimeError,
        match="Password reset URL is not configured",
    ):
        ServicePasswordReset._build_reset_url("test-token")


def test_password_reset_rejects_inactive_user(
    db_session: Session,
    user_factory,
) -> None:
    user = user_factory()
    user.is_active = False

    reset_token = PasswordResetToken(
        user_id=user.id,
        token_hash=ServicePasswordReset._hash_token("valid-token"),
        expires_at=datetime.now(UTC) + timedelta(minutes=5),
    )

    db_session.add(reset_token)
    db_session.flush()

    service = ServicePasswordReset(db_session)

    with pytest.raises(ServiceError) as error:
        service.confirm_reset("valid-token", "NewPassword456!")

    assert error.value.code == "invalid_token"
