"""Password reset workflow."""

import hashlib
import logging
import secrets
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.orm import Session
from sqlalchemy.sql.elements import ColumnElement

from app.config import settings
from app.models.password_reset_token import PasswordResetToken
from app.models.user import User
from app.services.database_errors import execute_database_operation
from app.services.email import send_password_reset_email
from app.services.errors import ServiceError
from app.services.password import hash_password

logger = logging.getLogger(__name__)

GENERIC_RESPONSE = "If the email address is registered, password reset instructions will be sent."


class ServicePasswordReset:
    """Creates, sends, validates and consumes password reset tokens."""

    generic_response = GENERIC_RESPONSE

    def __init__(self, db: Session) -> None:
        self.db = db

    def _execute_database_operation[T](
        self,
        operation: str,
        callback: Callable[[], T],
    ) -> T:
        """Execute a database operation with centralized error handling."""
        return execute_database_operation(
            self.db,
            "PasswordReset",
            operation,
            callback,
        )

    @staticmethod
    def _hash_token(token: str) -> str:
        return hashlib.sha256(token.encode("utf-8")).hexdigest()

    @staticmethod
    def _build_reset_url(token: str) -> str:
        if not settings.password_reset_url:
            raise RuntimeError("Password reset URL is not configured.")

        parts = urlsplit(settings.password_reset_url)
        query = dict(parse_qsl(parts.query, keep_blank_values=True))
        query["token"] = token

        return urlunsplit(
            (
                parts.scheme,
                parts.netloc,
                parts.path,
                urlencode(query),
                parts.fragment,
            )
        )

    def request_reset(self, email: str) -> tuple[str, str] | None:
        """Create a reset token and return email data for deferred delivery.

        Returning ``None`` for an unknown/ineligible address keeps the public
        response generic. SMTP delivery is deliberately not performed here.
        """

        return self._request_reset(User.email == email)

    def request_reset_for_user(self, user_id: UUID) -> tuple[str, str] | None:
        """Initiate a reset for an administrator-selected user."""
        return self._request_reset(User.id == user_id)

    def _request_reset(self, user_match: ColumnElement[bool]) -> tuple[str, str] | None:
        raw_token = secrets.token_urlsafe(32)
        now = datetime.now(UTC)

        def create_token() -> tuple[str, str] | None:
            user = self.db.scalar(
                select(User)
                .where(
                    user_match,
                    User.deleted_at.is_(None),
                    User.is_active.is_(True),
                )
                .with_for_update()
            )

            if user is None:
                return None

            try:
                reset_url = self._build_reset_url(raw_token)
            except (RuntimeError, ValueError):
                logger.exception("Password reset URL generation failed.")
                return None

            # Only the latest unconsumed token remains valid.
            self.db.execute(
                delete(PasswordResetToken).where(
                    PasswordResetToken.user_id == user.id,
                    PasswordResetToken.used_at.is_(None),
                )
            )

            reset_token = PasswordResetToken(
                user_id=user.id,
                token_hash=self._hash_token(raw_token),
                expires_at=now + timedelta(minutes=settings.password_reset_token_expire_minutes),
            )

            self.db.add(reset_token)
            self.db.flush()

            return user.email, reset_url

        return self._execute_database_operation("request_reset", create_token)

    @staticmethod
    def send_reset_email(recipient: str, reset_url: str) -> None:
        """Deliver the reset email after the HTTP response has been prepared."""

        try:
            send_password_reset_email(recipient, reset_url)
        except Exception:
            # SMTP is an external operation; do not expose its failures or
            # account existence through the password-reset route.
            logger.exception("Password reset email delivery failed.")

    def confirm_reset(self, token: str, new_password: str) -> None:
        """Consume a valid token and replace the user's password."""

        now = datetime.now(UTC)
        token_hash = self._hash_token(token)

        def consume_token() -> None:
            reset_token = self.db.scalar(
                select(PasswordResetToken)
                .where(
                    PasswordResetToken.token_hash == token_hash,
                    PasswordResetToken.used_at.is_(None),
                    PasswordResetToken.expires_at > now,
                )
                .with_for_update()
            )

            if reset_token is None:
                raise ServiceError(
                    "Invalid or expired password reset token.",
                    code="invalid_token",
                )

            user = self.db.scalar(
                select(User).where(
                    User.id == reset_token.user_id,
                    User.deleted_at.is_(None),
                    User.is_active.is_(True),
                )
            )

            if user is None:
                raise ServiceError(
                    "Invalid or expired password reset token.",
                    code="invalid_token",
                )

            user.password = hash_password(new_password)
            user.auth_version += 1
            reset_token.used_at = now

            # Invalidate any other outstanding reset token for this account.
            self.db.execute(
                delete(PasswordResetToken).where(
                    PasswordResetToken.user_id == user.id,
                    PasswordResetToken.id != reset_token.id,
                )
            )

            self.db.flush()

        self._execute_database_operation("confirm_reset", consume_token)
