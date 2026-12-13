# app/services/auth.py - Authentication service
import logging
import secrets
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import settings
from app.models.revoked_token import RevokedToken
from app.models.user import User
from app.repositories.user import UserRepository
from app.schemas.auth import TokenResponse
from app.services.base import ServiceError
from app.services.database_errors import execute_database_operation
from app.services.password import hash_password, verify_password
from app.services.token import (
    create_access_token,
    create_refresh_token,
    decode_access_token_claims,
    decode_refresh_token_claims_with_version,
)

# Used to mitigate username enumeration through timing differences.
_DUMMY_PASSWORD_HASH = hash_password(secrets.token_urlsafe(32))
logger = logging.getLogger(__name__)


class ServiceAuth:
    """Login flow: credentials, lockout and token issuance."""

    MAX_FAILED_ATTEMPTS = 5
    LOCKOUT_DURATION = timedelta(minutes=15)

    def __init__(self, db: Session) -> None:
        self.db = db
        self.users = UserRepository(db)

    def _execute_database_operation[T](
        self,
        entity_name: str,
        operation: str,
        callback: Callable[[], T],
    ) -> T:
        """Execute a database operation with centralized error handling."""
        return execute_database_operation(
            self.db,
            entity_name,
            operation,
            callback,
        )

    def authenticate(self, username: str, password: str) -> User:
        """Validates credentials and manages account lockout."""

        invalid = ServiceError(
            "Incorrect username or password",
            code="invalid_credentials",
        )

        user = self._execute_database_operation(
            "User",
            "find_for_authentication",
            lambda: self.users.find_by_username_or_email(username, for_update=True),
        )

        # Always perform password verification to reduce timing differences.
        password_hash = (
            user.password if user is not None and user.is_active else _DUMMY_PASSWORD_HASH
        )

        password_valid = verify_password(password, password_hash)
        now = datetime.now(UTC)

        if user is None or not user.is_active or not user.is_verified:
            logger.warning("Failed login for %s", username)
            raise invalid

        # Reject active lockouts without modifying their state.
        if user.locked_until is not None:
            locked_until = (
                user.locked_until
                if user.locked_until.tzinfo is not None
                else user.locked_until.replace(tzinfo=UTC)
            )

            if locked_until > now:
                logger.warning("Login attempt on locked account: %s", username)
                raise invalid

            # Expired lockout: reset the failure counter before processing
            # the current authentication attempt.
            user.locked_until = None
            user.failed_login_attempts = 0

        if not password_valid:
            user.failed_login_attempts += 1

            if user.failed_login_attempts >= self.MAX_FAILED_ATTEMPTS:
                user.locked_until = now + self.LOCKOUT_DURATION
                logger.warning("Account locked for excessive attempts: %s", username)

            # This commit is intentional: the failed-attempt counter must
            # persist even though authentication raises an exception.
            self._execute_database_operation(
                "User",
                "record_failed_login",
                self.db.commit,
            )
            raise invalid

        # Successful authentication resets the lockout state.
        user.failed_login_attempts = 0
        user.locked_until = None
        user.last_login = now

        self._execute_database_operation(
            "User",
            "record_successful_login",
            lambda: self.users.save(user),
        )

        return user

    def login(self, username: str, password: str) -> TokenResponse:
        user = self.authenticate(username, password)
        return self._issue_tokens(user)

    def _is_token_revoked(self, jti: str) -> bool:
        stmt = select(RevokedToken.jti).where(RevokedToken.jti == jti)

        return self._execute_database_operation(
            "RevokedToken",
            "check_revocation",
            lambda: self.db.scalar(stmt) is not None,
        )

    def _revoke_token(self, jti: str, user_id: UUID, expires_at: datetime) -> None:
        def revoke() -> None:
            self.db.add(
                RevokedToken(
                    jti=jti,
                    user_id=user_id,
                    expires_at=expires_at,
                )
            )
            self.db.flush()

        self._execute_database_operation(
            "RevokedToken",
            "revoke",
            revoke,
        )

    def refresh(self, refresh_token: str) -> TokenResponse:
        """Rotate refresh token and issue a new pair."""

        user_id, jti, expires_at, token_auth_version = decode_refresh_token_claims_with_version(
            refresh_token
        )

        if self._is_token_revoked(jti):
            raise ServiceError(
                "Refresh token has already been used or revoked",
                code="invalid_token",
            )

        user = self._execute_database_operation(
            "User",
            "find_for_refresh",
            lambda: self.users.find_by_id(user_id),
        )

        if (
            user is None
            or not user.is_active
            or not user.is_verified
            or user.auth_version != token_auth_version
        ):
            raise ServiceError("User inactive or session invalid", code="invalid_token")

        def revoke_refresh_token() -> None:
            try:
                self.db.add(
                    RevokedToken(
                        jti=jti,
                        user_id=user_id,
                        expires_at=expires_at,
                    )
                )
                self.db.flush()
            except IntegrityError as exc:
                # Another concurrent request may have already revoked this
                # token. Roll back before translating this domain condition.
                self.db.rollback()
                raise ServiceError(
                    "Refresh token has already been used or revoked",
                    code="invalid_token",
                ) from exc

        self._execute_database_operation(
            "RevokedToken",
            "rotate_refresh_token",
            revoke_refresh_token,
        )

        return self._issue_tokens(user)

    def logout(self, access_token: str, refresh_token: str) -> None:
        """Revoke access and refresh tokens during logout."""

        refresh_user_id, refresh_jti, refresh_expires_at, _ = (
            decode_refresh_token_claims_with_version(refresh_token)
        )

        try:
            access_user_id, access_jti, access_expires_at = decode_access_token_claims(access_token)
        except ServiceError as exc:
            if exc.code != "token_expired":
                raise
        else:
            if access_user_id != refresh_user_id:
                raise ServiceError(
                    "Tokens do not belong to the same user",
                    code="invalid_token",
                )

            if not self._is_token_revoked(access_jti):
                self._revoke_token(access_jti, access_user_id, access_expires_at)

        if not self._is_token_revoked(refresh_jti):
            self._revoke_token(refresh_jti, refresh_user_id, refresh_expires_at)

    def purge_expired_tokens(self) -> int:
        """Remove expired tokens from the blacklist."""
        stmt = delete(RevokedToken).where(RevokedToken.expires_at < datetime.now(UTC))

        def purge() -> int:
            result = self.db.execute(stmt)
            return result.rowcount or 0

        return self._execute_database_operation(
            "RevokedToken",
            "purge_expired",
            purge,
        )

    def _issue_tokens(self, user: User) -> TokenResponse:
        return TokenResponse(
            access_token=create_access_token(user.id, user.auth_version),
            refresh_token=create_refresh_token(user.id, user.auth_version),
            expires_in=settings.jwt_access_token_expire_minutes * 60,
        )
