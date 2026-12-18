# app/services/audit_service.py - Service for managing entity audit records
from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import func, select
from sqlalchemy.orm import InstrumentedAttribute, Session, joinedload

from app.models.audit import (
    EntityAudit,
    PermissionAudit,
    RoleAudit,
    RolePermissionsAudit,
    UserAudit,
    UserRolesAudit,
)
from app.models.item import Item
from app.models.item_audit import ItemAudit
from app.models.permission import Permission
from app.models.role import Role
from app.models.user import User


class AuditService:
    """Service for managing audit records."""

    @staticmethod
    def list_history(
        session: Session,
        model: type[
            UserAudit
            | RoleAudit
            | PermissionAudit
            | UserRolesAudit
            | RolePermissionsAudit
            | ItemAudit
        ],
        key: InstrumentedAttribute[UUID],
        entity_id: UUID,
        page: int,
        limit: int,
    ) -> dict:
        condition = key == entity_id
        total = session.scalar(select(func.count()).select_from(model).where(condition)) or 0
        rows = session.scalars(
            select(model)
            .options(joinedload(model.entity_audit))
            .where(condition)
            .order_by(model.record_timestamp.desc(), model.id.desc())
            .offset((page - 1) * limit)
            .limit(limit)
        ).all()
        total_pages = (total + limit - 1) // limit
        return {
            "items": rows,
            "total": total,
            "page": page,
            "limit": limit,
            "total_pages": total_pages,
            "has_next": page < total_pages,
            "has_prev": page > 1 and total > 0,
        }

    @staticmethod
    def _identity(session: Session, entity_type: str, operation: str) -> tuple[EntityAudit, UUID]:
        record_id, revision_id = uuid4(), uuid4()
        central = EntityAudit(
            id=record_id,
            revision_id=revision_id,
            entity_type=entity_type,
            operation=operation,
            actor_id=session.info.get("audit_actor_id"),
        )
        session.add(central)
        return central, revision_id

    @staticmethod
    def audit_user(session: Session, user: User, operation: str = "snapshot") -> None:
        """Create an audit record for a user entity."""
        central, revision_id = AuditService._identity(session, "user", operation)
        audit_record = UserAudit(
            entity_audit=central,
            user_id=user.id,
            version_id=revision_id,
            username=user.username,
            email=user.email,
            password=None,
            name=user.name,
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
    def audit_role(session: Session, role: Role, operation: str = "snapshot") -> None:
        """Create an audit record for a role entity."""
        central, revision_id = AuditService._identity(session, "role", operation)
        audit_record = RoleAudit(
            entity_audit=central,
            role_id=role.id,
            version_id=revision_id,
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
    def audit_permission(
        session: Session, permission: Permission, operation: str = "snapshot"
    ) -> None:
        """Create an audit record for a permission entity."""
        central, revision_id = AuditService._identity(session, "permission", operation)
        audit_record = PermissionAudit(
            entity_audit=central,
            permission_id=permission.id,
            version_id=revision_id,
            name=permission.name,
            description=permission.description,
            resource=permission.resource,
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
    def audit_item(session: Session, item: Item, operation: str = "snapshot") -> None:
        """Create an audit record for an item and its custody status."""
        central, revision_id = AuditService._identity(session, "item", operation)
        audit_record = ItemAudit(
            entity_audit=central,
            item_id=item.id,
            version_id=revision_id,
            name=item.name,
            status=item.status.value,
            created_at=item.created_at,
            updated_at=item.updated_at,
            deleted_at=item.deleted_at,
            created_by=item.created_by,
            updated_by=item.updated_by,
            deleted_by=item.deleted_by,
            version=item.version_id,
        )
        session.add(audit_record)

    @staticmethod
    def audit_user_role_assignment(
        session: Session,
        user_id: UUID,
        role_id: UUID,
        created_at: datetime | None = None,
        operation: str = "assign",
    ) -> None:
        """Create an audit record for a user-role assignment."""
        central, revision_id = AuditService._identity(session, "user_role", operation)
        audit_record = UserRolesAudit(
            entity_audit=central,
            version_id=revision_id,
            user_id=user_id,
            role_id=role_id,
            created_at=created_at,
        )
        session.add(audit_record)

    @staticmethod
    def audit_role_permission_assignment(
        session: Session,
        role_id: UUID,
        permission_id: UUID,
        created_at: datetime | None = None,
        operation: str = "assign",
    ) -> None:
        """Create an audit record for a role-permission assignment."""
        central, revision_id = AuditService._identity(session, "role_permission", operation)
        audit_record = RolePermissionsAudit(
            entity_audit=central,
            version_id=revision_id,
            role_id=role_id,
            permission_id=permission_id,
            created_at=created_at,
        )
        session.add(audit_record)
