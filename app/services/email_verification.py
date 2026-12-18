"""Registration and single-use email confirmation."""

import hashlib
import logging
import secrets
from datetime import UTC, datetime, timedelta
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import settings
from app.enum.permission_action import EnumPermissionAction
from app.models.email_verification_token import EmailVerificationToken
from app.models.permission import Permission
from app.models.role import Role
from app.models.user import User
from app.repositories.user import UserRepository
from app.schemas.auth import RegistrationRequest
from app.services.database_errors import execute_database_operation
from app.services.email import send_confirmation_email
from app.services.errors import ServiceError
from app.services.password import hash_password

logger = logging.getLogger(__name__)
GENERIC_RESPONSE = "If the account is eligible, confirmation instructions will be sent."
VIEWER_ACTIONS = {
    EnumPermissionAction.READ_USER,
    EnumPermissionAction.READ_ROLE,
    EnumPermissionAction.READ_ITEM,
}


class ServiceEmailVerification:
    def __init__(self, db: Session) -> None:
        self.db = db

    @staticmethod
    def _confirmation_url(token: str) -> str:
        if not settings.email_confirmation_url or not settings.smtp_host or not settings.smtp_from:
            raise RuntimeError(
                "Email confirmation URL and SMTP host and sender must be configured."
            )
        parts = urlsplit(settings.email_confirmation_url)
        if parts.scheme not in {"http", "https"} or not parts.netloc:
            raise RuntimeError("Email confirmation URL must be an absolute HTTP(S) URL.")
        query = dict(parse_qsl(parts.query, keep_blank_values=True))
        query["token"] = token
        return urlunsplit(
            (parts.scheme, parts.netloc, parts.path, urlencode(query), parts.fragment)
        )

    @staticmethod
    def _hash_token(token: str) -> str:
        return hashlib.sha256(token.encode("utf-8")).hexdigest()

    def _issue(self, user: User, *, assign_viewer: bool = False) -> tuple[str, str]:
        raw_token = secrets.token_urlsafe(32)
        url = self._confirmation_url(raw_token)
        record = self.db.scalar(
            select(EmailVerificationToken)
            .where(EmailVerificationToken.user_id == user.id)
            .with_for_update()
        )
        if record is None:
            record = EmailVerificationToken(user_id=user.id, assign_viewer=assign_viewer)
            self.db.add(record)
        record.email = user.email
        record.token_hash = self._hash_token(raw_token)
        record.expires_at = datetime.now(UTC) + timedelta(
            minutes=settings.email_confirmation_token_expire_minutes
        )
        record.used_at = None
        self.db.flush()
        return user.email, url

    def register(self, payload: RegistrationRequest) -> tuple[str, str]:
        self._confirmation_url("configuration-check")

        def create() -> tuple[str, str]:
            users = UserRepository(self.db)
            if users.find_by_username(payload.username, include_deleted=True) is not None:
                raise ServiceError("Username already registered", code="conflict")
            if users.find_by_email(payload.email, include_deleted=True) is not None:
                raise ServiceError("Email already registered", code="conflict")
            user = User(
                username=payload.username,
                email=str(payload.email),
                name=payload.name,
                password=hash_password(payload.password),
                is_active=True,
                is_verified=False,
            )
            self.db.add(user)
            self.db.flush()
            return self._issue(user, assign_viewer=True)

        return execute_database_operation(self.db, "User", "register", create)

    def request_confirmation(self, email: str) -> tuple[str, str] | None:
        self._confirmation_url("configuration-check")

        def issue() -> tuple[str, str] | None:
            user = self.db.scalar(
                select(User)
                .where(
                    User.email == email,
                    User.deleted_at.is_(None),
                    User.is_active.is_(True),
                    User.is_verified.is_(False),
                )
                .with_for_update()
            )
            return self._issue(user) if user is not None else None

        return execute_database_operation(self.db, "EmailVerification", "request", issue)

    @staticmethod
    def send_email(recipient: str, url: str) -> None:
        try:
            send_confirmation_email(recipient, url)
        except Exception:
            logger.exception("Email confirmation delivery failed.")

    def _viewer_role(self) -> Role:
        role = self.db.scalar(select(Role).where(Role.name == "viewer"))
        if role is None:
            try:
                with self.db.begin_nested():
                    role = Role(
                        name="viewer",
                        description="Default viewer",
                        is_default=True,
                        is_system=True,
                    )
                    self.db.add(role)
                    self.db.flush()
            except IntegrityError:
                role = self.db.scalar(select(Role).where(Role.name == "viewer"))
            if role is None:
                raise ServiceError("Could not provision viewer role", code="conflict")
        if role.deleted_at is not None or any(
            permission.action not in VIEWER_ACTIONS for permission in role.permissions
        ):
            raise ServiceError(
                "Viewer role is unavailable or has unsafe permissions", code="conflict"
            )
        for action in sorted(VIEWER_ACTIONS):
            permission = self.db.scalar(select(Permission).where(Permission.action == action))
            if permission is None:
                try:
                    with self.db.begin_nested():
                        permission = Permission(
                            name=action.value,
                            action=action,
                            resource=action.resource,
                        )
                        self.db.add(permission)
                        self.db.flush()
                except IntegrityError:
                    permission = self.db.scalar(
                        select(Permission).where(Permission.action == action)
                    )
            if permission is None:
                raise ServiceError("Could not provision viewer permission", code="conflict")
            if permission not in role.permissions:
                role.permissions.append(permission)
        return role

    def confirm(self, raw_token: str) -> None:
        now = datetime.now(UTC)
        token_hash = self._hash_token(raw_token)

        def consume() -> None:
            record = self.db.scalar(
                select(EmailVerificationToken).where(
                    EmailVerificationToken.token_hash == token_hash
                )
            )
            if record is None:
                raise ServiceError("Invalid or expired confirmation token", code="invalid_token")
            user = self.db.scalar(select(User).where(User.id == record.user_id).with_for_update())
            result = self.db.execute(
                update(EmailVerificationToken)
                .where(
                    EmailVerificationToken.id == record.id,
                    EmailVerificationToken.token_hash == token_hash,
                    EmailVerificationToken.used_at.is_(None),
                    EmailVerificationToken.expires_at > now,
                )
                .values(used_at=now)
                .execution_options(synchronize_session=False)
            )
            if result.rowcount != 1:
                raise ServiceError("Invalid or expired confirmation token", code="invalid_token")
            if (
                user is None
                or not user.is_active
                or user.deleted_at is not None
                or user.is_verified
                or user.email != record.email
            ):
                raise ServiceError("Invalid or expired confirmation token", code="invalid_token")
            if record.assign_viewer:
                viewer = self._viewer_role()
                if viewer not in user.roles:
                    user.roles.append(viewer)
                record.assign_viewer = False
            user.is_verified = True
            user.auth_version += 1
            self.db.flush()

        execute_database_operation(self.db, "EmailVerification", "confirm", consume)
