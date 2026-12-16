# app/services/user.py - Service for handling user-related business logic,
#  including role management, password updates, and security status
import logging
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import delete, func, select, update
from sqlalchemy.orm import Session

from app.models.email_verification_token import EmailVerificationToken
from app.models.password_reset_token import PasswordResetToken
from app.models.role import Role
from app.models.system_state import SystemState
from app.models.user import User
from app.repositories.role import RoleRepository
from app.repositories.user import UserRepository
from app.schemas.user import (
    UserCreateRequest,
    UserResponse,
    UserUpdateRequest,
)
from app.services.base import ServiceBase, ServiceError
from app.services.password import hash_password, verify_password
from app.services.permission_policy import PermissionPolicy
from app.validations.user import UserValidation

logger = logging.getLogger(__name__)


class ServiceUser(ServiceBase[User, UserCreateRequest, UserUpdateRequest, UserResponse]):
    """User service with user-specific rules."""

    def __init__(self, db: Session) -> None:
        self.users = UserRepository(db)
        self.roles = RoleRepository(db)
        super().__init__(db, self.users, UserResponse)

    def _lock_admin_state(self) -> None:
        state_id = self.db.scalar(
            select(SystemState.id).where(SystemState.id == 1).with_for_update()
        )
        if state_id is None:
            raise ServiceError("Administrator state is unavailable", code="service_error")

    @staticmethod
    def _is_active_admin(user: User) -> bool:
        return (
            user.is_active
            and user.deleted_at is None
            and any(role.name == "admin" and role.deleted_at is None for role in user.roles)
        )

    def _ensure_admin_remains(self, user: User, will_remain_admin: bool) -> None:
        if not self._is_active_admin(user) or will_remain_admin:
            return

        active_admins = self.db.scalar(
            select(func.count(User.id))
            .join(User.roles)
            .where(
                User.is_active.is_(True),
                User.deleted_at.is_(None),
                Role.name == "admin",
                Role.deleted_at.is_(None),
            )
        )
        if active_admins is not None and active_admins <= 1:
            raise ServiceError(
                "The last active administrator cannot be removed",
                code="conflict",
            )

    def _resolve_roles(self, role_ids: list[UUID]) -> list:
        if len(role_ids) < UserValidation.MIN_ROLES_PER_USER:
            raise ServiceError(
                "At least one role must be assigned to the user",
                code="validation_error",
            )

        self._validate_ids(role_ids, UserValidation.MAX_ROLES_PER_USER, "roles")
        roles = self.roles.find_by_ids(role_ids)
        self._check_found(roles, role_ids, "roles")
        return list(roles)

    def create(self, dto: UserCreateRequest, current_user_id: UUID | None = None) -> UserResponse:
        if self.users.find_by_username(dto.username, include_deleted=True) is not None:
            raise ServiceError("Username already registered", code="conflict")
        if self.users.find_by_email(dto.email, include_deleted=True) is not None:
            raise ServiceError("Email already registered", code="conflict")

        data = dto.model_dump(exclude_unset=True, exclude={"password", "role_ids"})
        user = User(**data, password=hash_password(dto.password))

        roles = self._resolve_roles(dto.role_ids) if dto.role_ids else self.roles.find_defaults()

        PermissionPolicy.ensure_can_assign_roles(
            self.db,
            current_user_id,
            roles,
        )

        user.roles = roles

        self._stamp(user, current_user_id, created=True)
        self.users.save(user)
        return self._to_dto(user)

    def update(
        self,
        id: UUID,
        dto: UserUpdateRequest,
        current_user_id: UUID | None = None,
    ) -> UserResponse:
        deactivating = dto.is_active is False and "is_active" in dto.model_fields_set
        if deactivating:
            self._lock_admin_state()

        user = self._get_or_404(id)
        self._check_expected_version(user, dto.version_id)
        if current_user_id == user.id and "is_active" in dto.model_fields_set:
            raise ServiceError(
                "Users cannot change their own activation status",
                code="forbidden",
            )
        if deactivating:
            self._ensure_admin_remains(user, will_remain_admin=False)

        data = dto.model_dump(exclude_unset=True, exclude={"password", "role_ids", "version_id"})
        email_changed = "email" in data and data["email"] != user.email

        if (
            "username" in data
            and data["username"] != user.username
            and self.users.find_by_username(data["username"], include_deleted=True) is not None
        ):
            raise ServiceError("Username already registered", code="conflict")

        if (
            "email" in data
            and data["email"] != user.email
            and self.users.find_by_email(data["email"], include_deleted=True) is not None
        ):
            raise ServiceError("Email already registered", code="conflict")

        if email_changed:
            user.is_verified = False
            user.auth_version += 1
            token = self.db.scalar(
                select(EmailVerificationToken).where(EmailVerificationToken.user_id == user.id)
            )
            if token is not None:
                token.used_at = datetime.now(UTC)

        # Invalidate existing tokens when account status changes.
        if "is_active" in data and data["is_active"] != user.is_active:
            user.auth_version += 1

        for field, value in data.items():
            setattr(user, field, value)

        self._stamp(user, current_user_id)

        def save_user() -> None:
            self.users.save(user)
            if email_changed:
                self.db.execute(
                    delete(PasswordResetToken).where(PasswordResetToken.user_id == user.id)
                )

        self._execute_database_operation(
            "update",
            save_user,
        )
        return self._to_dto(user)

    def get_by_email(self, email: str, include_deleted: bool = False) -> UserResponse | None:
        user = self.users.find_by_email(email, include_deleted=include_deleted)
        return self._to_dto(user) if user else None

    def get_by_username(self, username: str, include_deleted: bool = False) -> UserResponse | None:
        user = self.users.find_by_username(username, include_deleted=include_deleted)
        return self._to_dto(user) if user else None

    def update_roles(
        self,
        user_id: UUID,
        role_ids: list[UUID],
        expected_version: int,
        current_user_id: UUID | None = None,
    ) -> UserResponse:
        self._lock_admin_state()
        user = self._get_or_404(user_id)
        self._check_expected_version(user, expected_version)
        roles = self._resolve_roles(role_ids)

        PermissionPolicy.ensure_can_assign_roles(
            self.db,
            current_user_id,
            roles,
        )

        self._ensure_admin_remains(
            user,
            will_remain_admin=any(
                role.name == "admin" and role.deleted_at is None for role in roles
            ),
        )

        user.roles = roles
        self._stamp(user, current_user_id)
        self._execute_database_operation(
            "update",
            lambda: self.users.save(user),
        )
        return self._to_dto(user)

    def set_password(
        self, user_id: UUID, password: str, current_user_id: UUID | None = None
    ) -> bool:
        user = self._get_or_404(user_id)
        self._replace_password(user, password, current_user_id)
        return True

    def change_own_password(
        self,
        user_id: UUID,
        current_password: str,
        new_password: str,
    ) -> None:
        user = self.db.scalar(
            select(User).where(User.id == user_id, User.deleted_at.is_(None)).with_for_update()
        )
        if user is None or not user.is_active or not user.is_verified:
            raise ServiceError("User inactive or session invalid", code="invalid_token")

        if not verify_password(current_password, user.password):
            raise ServiceError("Current password is incorrect", code="invalid_credentials")

        self._replace_password(user, new_password, user_id)

    def _replace_password(
        self,
        user: User,
        password: str,
        current_user_id: UUID | None,
    ) -> None:
        user.password = hash_password(password)
        user.auth_version += 1
        self._stamp(user, current_user_id)
        self.users.save(user)

    def unlock_account(self, user_id: UUID, current_user_id: UUID | None = None) -> bool:
        """Manual unlock (admins only)."""
        user = self._get_or_404(user_id)
        user.failed_login_attempts = 0
        user.locked_until = None
        self._stamp(user, current_user_id)
        self.users.save(user)
        logger.info("Account unlocked: %s by user %s", user.username, current_user_id)
        return True

    def get_security_status(self, user_id: UUID) -> dict[str, Any]:
        """Security status (admins only)."""
        user = self._get_or_404(user_id)
        locked_until = user.locked_until
        if locked_until is not None and locked_until.tzinfo is None:
            locked_until = locked_until.replace(tzinfo=UTC)
        return {
            "is_locked": locked_until is not None and locked_until > datetime.now(UTC),
            "failed_attempts": user.failed_login_attempts,
            "locked_until": locked_until,
            "last_login": user.last_login,
            "is_active": user.is_active,
            "is_verified": user.is_verified,
        }

    def create_first_user(self, data: UserCreateRequest) -> UserResponse:
        """Creates the first admin user atomically."""

        # Atomically claim the bootstrap operation.
        result = self.db.execute(
            update(SystemState)
            .where(
                SystemState.id == 1,
                SystemState.bootstrap_completed.is_(False),
            )
            .values(bootstrap_completed=True)
            .execution_options(synchronize_session=False)
        )

        # No row updated means bootstrap is already completed or claimed.
        if result.rowcount != 1:
            raise ServiceError(
                "First user already exists.",
                "conflict",
            )

        admin_role = self.db.query(Role).filter(Role.name == "admin").first()

        if admin_role is None:
            admin_role = Role(
                name="admin",
                description="System administrator",
                is_default=False,
                is_system=True,
            )
            self.db.add(admin_role)
            self.db.flush()

        user = User(
            username=data.username,
            email=data.email,
            password=hash_password(data.password),
            name=data.name,
            roles=[admin_role],
        )

        self.db.add(user)
        self.db.flush()
        self.db.refresh(user)

        return UserResponse.model_validate(
            user,
            from_attributes=True,
        )

    def soft_delete(self, id: UUID, current_user_id: UUID | None = None) -> bool:
        self._lock_admin_state()
        user = self._get_or_404(id)
        self._ensure_admin_remains(user, will_remain_admin=False)
        user.auth_version += 1
        self._stamp(user, current_user_id)

        if not self.users.soft_delete_by_id(id, current_user_id):
            raise ServiceError(
                f"{self._name()} with id {id} not found",
                code="not_found",
            )

        return True

    def delete(self, id: UUID) -> bool:
        self._lock_admin_state()
        user = self._get_or_404(id, include_deleted=True)
        self._ensure_admin_remains(user, will_remain_admin=False)
        return super().delete(id)

    def restore(self, id: UUID, current_user_id: UUID | None = None) -> UserResponse:
        user = self.users.restore_by_id(id, restored_by=current_user_id)

        if user is None:
            raise ServiceError(
                f"{self._name()} with id {id} not found or not deleted",
                code="invalid_operation",
            )

        user.auth_version += 1
        self.users.save(user)

        return self._to_dto(user)
