from typing import Literal

from pydantic import Field

from app.enum.permission_action import EnumPermissionAction
from app.schemas.base import SchemaBase


class ListQuery(SchemaBase):
    page: int = Field(default=1, ge=1)
    limit: int = Field(default=20, ge=1, le=100)
    sort_by: str = "created_at"
    sort_order: Literal["asc", "desc"] = "desc"

    def filters(self) -> dict[str, object]:
        return self.model_dump(
            exclude={"page", "limit", "sort_by", "sort_order"}, exclude_none=True
        )


class UserListQuery(ListQuery):
    sort_by: Literal[
        "id", "created_at", "updated_at", "username", "email", "is_active", "is_verified"
    ] = "created_at"
    username: str | None = Field(default=None, min_length=1, max_length=100)
    email: str | None = Field(default=None, min_length=1, max_length=255)
    name: str | None = Field(default=None, min_length=1, max_length=100)
    is_active: bool | None = None
    is_verified: bool | None = None


class RoleListQuery(ListQuery):
    sort_by: Literal["id", "created_at", "updated_at", "name", "is_default", "is_system"] = (
        "created_at"
    )
    name: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = Field(default=None, min_length=1, max_length=255)
    is_default: bool | None = None
    is_system: bool | None = None


class PermissionListQuery(ListQuery):
    sort_by: Literal["id", "created_at", "updated_at", "name", "resource", "action"] = "created_at"
    name: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = Field(default=None, min_length=1, max_length=255)
    resource: str | None = Field(default=None, min_length=1, max_length=32)
    action: EnumPermissionAction | None = None
