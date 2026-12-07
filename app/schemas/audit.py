"""Historical snapshots exposed only to administrators."""

from datetime import datetime
from uuid import UUID

from pydantic import Field

from app.enum.permission_action import EnumPermissionAction
from app.schemas.base import SchemaBase


class HistoricalEvent(SchemaBase):
    revision_id: UUID
    operation: str
    actor_id: UUID | None
    created_at: datetime


class HistoricalRecord(SchemaBase):
    id: UUID
    version_id: UUID
    record_timestamp: datetime
    event: HistoricalEvent = Field(validation_alias="entity_audit")


class UserHistory(HistoricalRecord):
    user_id: UUID
    username: str | None
    email: str | None
    first_name: str | None
    last_name: str | None
    is_active: bool | None
    is_verified: bool | None
    deleted_at: datetime | None
    version: int | None


class RoleHistory(HistoricalRecord):
    role_id: UUID
    name: str | None
    description: str | None
    is_default: bool | None
    is_system: bool | None
    deleted_at: datetime | None
    version: int | None


class PermissionHistory(HistoricalRecord):
    permission_id: UUID
    name: str | None
    description: str | None
    action: EnumPermissionAction | None
    deleted_at: datetime | None
    version: int | None


class UserRoleHistory(HistoricalRecord):
    user_id: UUID
    role_id: UUID


class RolePermissionHistory(HistoricalRecord):
    role_id: UUID
    permission_id: UUID
