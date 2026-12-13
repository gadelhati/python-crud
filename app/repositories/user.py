# app/repositories/user.py - Repository for managing User
# entities with support for soft deletion
from sqlalchemy import Select, or_
from sqlalchemy.orm import selectinload

from app.models.role import Role
from app.models.user import User
from app.repositories.base import SoftDeleteRepository


class UserRepository(SoftDeleteRepository[User]):
    model = User

    filter_fields = {
        "username": User.username,
        "email": User.email,
        "name": User.name,
        "is_active": User.is_active,
        "is_verified": User.is_verified,
    }
    text_filter_fields = frozenset({"username", "email", "name"})
    sort_fields = {
        "username": User.username,
        "email": User.email,
        "is_active": User.is_active,
        "is_verified": User.is_verified,
    }

    def _list_select(self, *, include_deleted: bool = False) -> Select[tuple[User]]:
        return self._select(include_deleted=include_deleted).options(
            selectinload(User.roles).selectinload(Role.permissions)
        )

    def find_by_username(self, username: str, *, include_deleted: bool = False) -> User | None:
        stmt = self._select(include_deleted=include_deleted).where(User.username == username)
        return self.db.scalar(stmt)

    def find_by_email(self, email: str, *, include_deleted: bool = False) -> User | None:
        stmt = self._select(include_deleted=include_deleted).where(User.email == email)
        return self.db.scalar(stmt)

    def find_by_username_or_email(
        self, identifier: str, *, include_deleted: bool = False, for_update: bool = False
    ) -> User | None:
        stmt = (
            self._select(include_deleted=include_deleted)
            .options(selectinload(User.roles).selectinload(Role.permissions))
            .where(or_(User.username == identifier, User.email == identifier))
        )
        if for_update:
            # Serializes concurrent login attempts per account on PostgreSQL.
            stmt = stmt.with_for_update()
        return self.db.scalar(stmt)
