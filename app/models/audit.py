# app/models/audit.py - Audit tables for tracking entity changes
from datetime import UTC, datetime
from uuid import UUID, uuid4

from sqlalchemy import (
    DateTime,
    Enum,
    ForeignKey,
    String,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, declared_attr, mapped_column, relationship

from app.models.base import Base, EntityBase, IdMixin


class EntityAudit(EntityBase):
    """Central record for a historical entity version."""

    __tablename__ = "entity_aud"

    revision_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), unique=True, nullable=False)
    entity_type: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    operation: Mapped[str] = mapped_column(String(32), nullable=False)
    actor_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)


class AuditRecordMixin:
    """Mixin for audit tables - adds version_id UUID to track changes."""

    version_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), default=uuid4, nullable=False)
    record_timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), server_default=func.now()
    )

    @declared_attr
    def entity_audit(cls) -> Mapped[EntityAudit]:  # noqa: N805
        return relationship()


class UserAudit(Base, IdMixin, AuditRecordMixin):
    """Audit table for User entity changes."""

    __tablename__ = "user_aud"

    id: Mapped[UUID] = mapped_column(ForeignKey("entity_aud.id"), primary_key=True)

    # Reference to original entity
    user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        index=True,
        nullable=False,
    )

    # User fields
    username: Mapped[str] = mapped_column(String(100), nullable=True)
    email: Mapped[str] = mapped_column(String(255), nullable=True)
    password: Mapped[str] = mapped_column(String(256), nullable=True)
    name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    is_active: Mapped[bool | None] = mapped_column(nullable=True)
    is_verified: Mapped[bool | None] = mapped_column(nullable=True)
    last_login: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    failed_login_attempts: Mapped[int | None] = mapped_column(nullable=True)
    locked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    auth_version: Mapped[int | None] = mapped_column(nullable=True)

    # Audit metadata
    created_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_by: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    updated_by: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    deleted_by: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    version: Mapped[int | None] = mapped_column(nullable=True)

    def __repr__(self) -> str:
        return f"UserAudit(user_id={self.user_id!r}, version_id={self.version_id!r})"


class RoleAudit(Base, IdMixin, AuditRecordMixin):
    """Audit table for Role entity changes."""

    __tablename__ = "role_aud"

    id: Mapped[UUID] = mapped_column(ForeignKey("entity_aud.id"), primary_key=True)

    # Reference to original entity
    role_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        index=True,
        nullable=False,
    )

    # Role fields
    name: Mapped[str] = mapped_column(String(100), nullable=True)
    description: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_default: Mapped[bool | None] = mapped_column(nullable=True)
    is_system: Mapped[bool | None] = mapped_column(nullable=True)

    # Audit metadata
    created_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_by: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    updated_by: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    deleted_by: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    version: Mapped[int | None] = mapped_column(nullable=True)

    def __repr__(self) -> str:
        return f"RoleAudit(role_id={self.role_id!r}, version_id={self.version_id!r})"


class PermissionAudit(Base, IdMixin, AuditRecordMixin):
    """Audit table for Permission entity changes."""

    __tablename__ = "permission_aud"

    id: Mapped[UUID] = mapped_column(ForeignKey("entity_aud.id"), primary_key=True)

    # Reference to original entity
    permission_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        index=True,
        nullable=False,
    )

    # Permission fields
    name: Mapped[str] = mapped_column(String(100), nullable=True)
    description: Mapped[str | None] = mapped_column(String(255), nullable=True)
    resource: Mapped[str | None] = mapped_column(String(32), nullable=True)
    action: Mapped[str | None] = mapped_column(
        Enum(
            "create:user",
            "read:user",
            "update:user",
            "delete:user",
            "execute:user",
            "create:role",
            "read:role",
            "update:role",
            "delete:role",
            "execute:role",
            "create:permission",
            "read:permission",
            "update:permission",
            "delete:permission",
            "execute:permission",
            "create:item",
            "read:item",
            "update:item",
            "delete:item",
            "execute:item",
            "submit:item",
            "do:item",
            "verify:item",
            "approve:item",
            "review:item",
            name="enum_permission_action",
        ),
        nullable=True,
    )

    # Audit metadata
    created_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_by: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    updated_by: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    deleted_by: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    version: Mapped[int | None] = mapped_column(nullable=True)

    def __repr__(self) -> str:
        return (
            f"PermissionAudit(permission_id={self.permission_id!r}, version_id={self.version_id!r})"
        )


class UserRolesAudit(Base, IdMixin, AuditRecordMixin):
    """Audit table for user_roles junction table changes."""

    __tablename__ = "user_roles_aud"

    id: Mapped[UUID] = mapped_column(ForeignKey("entity_aud.id"), primary_key=True)

    user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
        index=True,
    )
    role_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
        index=True,
    )
    created_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    def __repr__(self) -> str:
        return (
            f"UserRolesAudit("
            f"user_id={self.user_id!r}, "
            f"role_id={self.role_id!r}, "
            f"version_id={self.version_id!r}"
            f")"
        )


class RolePermissionsAudit(Base, IdMixin, AuditRecordMixin):
    """Audit table for role_permissions junction table changes."""

    __tablename__ = "role_permissions_aud"

    id: Mapped[UUID] = mapped_column(ForeignKey("entity_aud.id"), primary_key=True)

    role_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
        index=True,
    )
    permission_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
        index=True,
    )
    created_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    def __repr__(self) -> str:
        return (
            f"RolePermissionsAudit("
            f"role_id={self.role_id!r}, "
            f"permission_id={self.permission_id!r}, "
            f"version_id={self.version_id!r}"
            f")"
        )
