# app/services/audit_service.py - Service for managing entity audit records
from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy.orm import Session

from app.models.audit import (
    PermissionAudit,
    RoleAudit,
    RolePermissionsAudit,
    UserAudit,
    UserRolesAudit,
)
from app.models.permission import Permission
from app.models.role import Role
from app.models.user import User


class AuditService:
    """Service for managing audit records."""

    @staticmethod
    def audit_user(session: Session, user: User) -> None:
        """Create an audit record for a user entity."""
        audit_record = UserAudit(
            user_id=user.id,
            version_id=uuid4(),
            username=user.username,
            email=user.email,
            password=user.password,
            first_name=user.first_name,
            last_name=user.last_name,
            is_active=user.is_active,
            is_verified=user.is_verified,
            last_login=user.last_login,
            failed_login_attempts=user.failed_login_attempts,
            locked_until=user.locked_until,
            auth_version=user.auth_version,
            created_at=user.created_at,
            updated_at=user.updated_at,
            deleted_at=user.deleted_at,
            created_by=user.created_by,
            updated_by=user.updated_by,
            deleted_by=user.deleted_by,
            version=user.version_id,
        )
        session.add(audit_record)

    @staticmethod
    def audit_role(session: Session, role: Role) -> None:
        """Create an audit record for a role entity."""
        audit_record = RoleAudit(
            role_id=role.id,
            version_id=uuid4(),
            name=role.name,
            description=role.description,
            is_default=role.is_default,
            is_system=role.is_system,
            created_at=role.created_at,
            updated_at=role.updated_at,
            deleted_at=role.deleted_at,
            created_by=role.created_by,
            updated_by=role.updated_by,
            deleted_by=role.deleted_by,
            version=role.version_id,
        )
        session.add(audit_record)

    @staticmethod
    def audit_permission(session: Session, permission: Permission) -> None:
        """Create an audit record for a permission entity."""
        audit_record = PermissionAudit(
            permission_id=permission.id,
            version_id=uuid4(),
            name=permission.name,
            description=permission.description,
            action=permission.action,
            created_at=permission.created_at,
            updated_at=permission.updated_at,
            deleted_at=permission.deleted_at,
            created_by=permission.created_by,
            updated_by=permission.updated_by,
            deleted_by=permission.deleted_by,
            version=permission.version_id,
        )
        session.add(audit_record)

    @staticmethod
    def audit_user_role_assignment(
        session: Session, user_id: UUID, role_id: UUID, created_at: datetime | None = None
    ) -> None:
        """Create an audit record for a user-role assignment."""
        audit_record = UserRolesAudit(
            version_id=uuid4(),
            user_id=user_id,
            role_id=role_id,
            created_at=created_at,
        )
        session.add(audit_record)

    @staticmethod
    def audit_role_permission_assignment(
        session: Session, role_id: UUID, permission_id: UUID, created_at: datetime | None = None
    ) -> None:
        """Create an audit record for a role-permission assignment."""
        audit_record = RolePermissionsAudit(
            version_id=uuid4(),
            role_id=role_id,
            permission_id=permission_id,
            created_at=created_at,
        )
        session.add(audit_record)
