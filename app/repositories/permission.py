# app/repositories/permission.py - Repository for managing Permission
# entities with support for soft deletion
from sqlalchemy import select

from app.enum.permission_action import EnumPermissionAction
from app.models.permission import Permission
from app.repositories.base import SoftDeleteRepository


class PermissionRepository(SoftDeleteRepository[Permission]):
    model = Permission
    filter_fields = {
        "name": Permission.name,
        "description": Permission.description,
        "resource": Permission.resource,
        "action": Permission.action,
    }
    text_filter_fields = frozenset({"name", "description"})
    sort_fields = {
        "name": Permission.name,
        "resource": Permission.resource,
        "action": Permission.action,
    }

    def find_by_name(self, name: str, *, include_deleted: bool = False) -> Permission | None:
        stmt = self._select(include_deleted=include_deleted).where(Permission.name == name)
        return self.db.scalar(stmt)

    def find_by_action(
        self, action: EnumPermissionAction, *, include_deleted: bool = False
    ) -> list[Permission]:
        stmt = self._select(include_deleted=include_deleted).where(Permission.action == action)
        return list(self.db.scalars(stmt))

    def find_all_actions(self) -> set[EnumPermissionAction]:
        """Actions already stored, including soft-deleted ones."""
        return set(self.db.scalars(select(Permission.action)))
