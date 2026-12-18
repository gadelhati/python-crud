"""Registration and email confirmation behavior."""

from datetime import UTC, datetime, timedelta
from urllib.parse import parse_qs, urlsplit
from uuid import uuid4

import pytest
from sqlalchemy import select

from app.config import settings
from app.enum.permission_action import EnumPermissionAction
from app.models.email_verification_token import EmailVerificationToken
from app.models.role import Role
from app.models.user import User
from app.services.token import create_access_token, create_refresh_token

pytestmark = pytest.mark.integration


@pytest.fixture
def confirmation_mail(monkeypatch):
    sent = []
    monkeypatch.setattr(settings, "email_confirmation_url", "https://example.com/confirm")
    monkeypatch.setattr(settings, "smtp_host", "smtp.example.com")
    monkeypatch.setattr(settings, "smtp_from", "noreply@example.com")
    monkeypatch.setattr(
        "app.services.email_verification.send_confirmation_email",
        lambda email, url: sent.append((email, parse_qs(urlsplit(url).query)["token"][0])),
    )
    return sent


@pytest.fixture
def payload():
    suffix = uuid4().hex
    return {
        "username": f"registered_{suffix}",
        "email": f"registered.{suffix}@example.com",
        "name": "Registered User",
        "password": "Registered Password 123!",
    }


def test_registration_confirmation_and_login(client, db_session, confirmation_mail, payload):
    base = f"/api/v{settings.api_version}"
    response = client.post(f"{base}/registration", json=payload)
    assert response.status_code == 202, response.text
    user = db_session.scalar(select(User).where(User.username == payload["username"]))
    assert user is not None
    assert not user.is_verified
    assert user.roles == []
    assert user.password != payload["password"]
    token = confirmation_mail[-1][1]
    saved = db_session.scalar(
        select(EmailVerificationToken).where(EmailVerificationToken.user_id == user.id)
    )
    assert saved.token_hash != token
    assert client.post(f"{base}/login", json=payload).status_code == 401

    confirmed = client.post(f"{base}/registration/confirmation/confirm", json={"token": token})
    assert confirmed.status_code == 204, confirmed.text
    db_session.expire_all()
    user = db_session.get(User, user.id)
    assert user.is_verified
    assert [role.name for role in user.roles] == ["viewer"]
    assert {permission.action for permission in user.roles[0].permissions} == {
        EnumPermissionAction.READ_USER,
        EnumPermissionAction.READ_ROLE,
        EnumPermissionAction.READ_ITEM,
    }
    assert (
        client.post(f"{base}/registration/confirmation/confirm", json={"token": token}).status_code
        == 401
    )
    login = client.post(
        f"{base}/login", json={"username": payload["email"], "password": payload["password"]}
    )
    assert login.status_code == 200, login.text
    assert login.json()["expires_in"] == settings.jwt_access_token_expire_minutes * 60
    assert (
        client.get(
            f"{base}/user/audit",
            headers={"Authorization": f"Bearer {login.json()['access_token']}"},
        ).status_code
        == 403
    )


def test_registration_rejects_role_injection_and_duplicates(client, confirmation_mail, payload):
    url = f"/api/v{settings.api_version}/registration"
    assert client.post(url, json={**payload, "role_ids": []}).status_code == 422
    assert client.post(url, json={**payload, "name": ""}).status_code == 422
    assert client.post(url, json=payload).status_code == 202
    assert client.post(url, json=payload).status_code == 409
    assert len(confirmation_mail) == 1


def test_resend_invalidates_previous_token_and_expiration(
    client, db_session, confirmation_mail, payload
):
    base = f"/api/v{settings.api_version}/registration"
    assert client.post(base, json=payload).status_code == 202
    first = confirmation_mail[-1][1]
    existing = client.post(f"{base}/confirmation/request", json={"email": payload["email"]})
    unknown = client.post(f"{base}/confirmation/request", json={"email": "unknown@example.com"})
    assert existing.status_code == unknown.status_code == 202
    assert existing.json() == unknown.json()
    second = confirmation_mail[-1][1]
    assert second != first
    assert client.post(f"{base}/confirmation/confirm", json={"token": first}).status_code == 401
    record = db_session.scalar(
        select(EmailVerificationToken).where(EmailVerificationToken.email == payload["email"])
    )
    record.expires_at = datetime.now(UTC) - timedelta(seconds=1)
    db_session.flush()
    assert client.post(f"{base}/confirmation/confirm", json={"token": second}).status_code == 401
    assert (
        client.post(f"{base}/confirmation/request", json={"email": payload["email"]}).status_code
        == 202
    )
    assert (
        client.post(
            f"{base}/confirmation/confirm", json={"token": confirmation_mail[-1][1]}
        ).status_code
        == 204
    )


def test_existing_admin_must_confirm_without_losing_roles(
    client, db_session, user_factory, role_factory, confirmation_mail
):
    role = db_session.query(Role).filter(Role.name == "admin").first() or role_factory(
        name="admin", is_system=True
    )
    user = user_factory(roles=[role], is_verified=False)
    base = f"/api/v{settings.api_version}"
    old_access = create_access_token(user.id, user.auth_version)
    old_refresh = create_refresh_token(user.id, user.auth_version)
    assert (
        client.get(f"{base}/user", headers={"Authorization": f"Bearer {old_access}"}).status_code
        == 401
    )
    assert (
        client.post(f"{base}/login/refresh", json={"refresh_token": old_refresh}).status_code == 401
    )
    assert (
        client.post(
            f"{base}/registration/confirmation/request", json={"email": user.email}
        ).status_code
        == 202
    )
    assert (
        client.post(
            f"{base}/registration/confirmation/confirm", json={"token": confirmation_mail[-1][1]}
        ).status_code
        == 204
    )
    assert (
        client.get(f"{base}/user", headers={"Authorization": f"Bearer {old_access}"}).status_code
        == 401
    )
    assert (
        client.post(f"{base}/login/refresh", json={"refresh_token": old_refresh}).status_code == 401
    )
    login = client.post(
        f"{base}/login", json={"username": user.username, "password": "UserPassword123!"}
    )
    assert login.status_code == 200
    assert (
        client.get(
            f"{base}/user/audit",
            headers={"Authorization": f"Bearer {login.json()['access_token']}"},
        ).status_code
        == 200
    )


def test_confirmation_rejects_privileged_viewer_without_consuming_token(
    client, db_session, permission_factory, confirmation_mail, payload
):
    unsafe = permission_factory(EnumPermissionAction.UPDATE_USER)
    viewer = db_session.query(Role).filter(Role.name == "viewer").one()
    viewer.permissions.append(unsafe)
    db_session.flush()
    base = f"/api/v{settings.api_version}/registration"
    assert client.post(base, json=payload).status_code == 202
    token = confirmation_mail[-1][1]
    assert client.post(f"{base}/confirmation/confirm", json={"token": token}).status_code == 409
    db_session.refresh(viewer)
    viewer.permissions.remove(unsafe)
    db_session.flush()
    assert client.post(f"{base}/confirmation/confirm", json={"token": token}).status_code == 204


def test_email_change_invalidates_sessions_and_old_confirmation(
    client, db_session, user_factory, confirmation_mail, auth_headers
):
    user = user_factory()
    base = f"/api/v{settings.api_version}"
    login = client.post(
        f"{base}/login", json={"username": user.username, "password": "UserPassword123!"}
    )
    access = login.json()["access_token"]
    refresh = login.json()["refresh_token"]
    db_session.refresh(user)
    update = {
        "username": user.username,
        "email": "new-address@example.com",
        "name": user.name,
        "version_id": user.version_id,
    }
    assert (
        client.put(f"{base}/user/{user.id}", json=update, headers=auth_headers).status_code == 200
    )
    assert (
        client.get(
            f"{base}/user/{user.id}", headers={"Authorization": f"Bearer {access}"}
        ).status_code
        == 401
    )
    assert client.post(f"{base}/login/refresh", json={"refresh_token": refresh}).status_code == 401
    assert (
        client.post(
            f"{base}/registration/confirmation/request", json={"email": update["email"]}
        ).status_code
        == 202
    )
    old_confirmation = confirmation_mail[-1][1]
    db_session.refresh(user)
    update["email"] = "another-address@example.com"
    update["version_id"] = user.version_id
    assert (
        client.put(f"{base}/user/{user.id}", json=update, headers=auth_headers).status_code == 200
    )
    assert (
        client.post(
            f"{base}/registration/confirmation/confirm", json={"token": old_confirmation}
        ).status_code
        == 401
    )
