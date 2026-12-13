# app/repositories/role.py - Repository for managing Role
# entities with support for soft deletion
from sqlalchemy import Select
from sqlalchemy.orm import selectinload

from app.models.role import Role
from app.repositories.base import SoftDeleteRepository


class RoleRepository(SoftDeleteRepository[Role]):
    model = Role
    filter_fields = {
        "name": Role.name,
        "description": Role.description,
        "is_default": Role.is_default,
        "is_system": Role.is_system,
    }
    text_filter_fields = frozenset({"name", "description"})
    sort_fields = {"name": Role.name, "is_default": Role.is_default, "is_system": Role.is_system}

    def find_by_name(self, name: str, *, include_deleted: bool = False) -> Role | None:
        stmt = self._select(include_deleted=include_deleted).where(Role.name == name)
        return self.db.scalar(stmt)

    def _list_select(self, *, include_deleted: bool = False) -> Select[tuple[Role]]:
        return self._select(include_deleted=include_deleted).options(selectinload(Role.permissions))

    def find_defaults(self, *, include_deleted: bool = False) -> list[Role]:
        stmt = self._select(include_deleted=include_deleted).where(Role.is_default.is_(True))
        return list(self.db.scalars(stmt))
