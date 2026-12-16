"""Service for handling permission-related business logic."""

from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.enum.permission_action import EnumPermissionAction
from app.models.permission import Permission
from app.repositories.permission import PermissionRepository
from app.schemas.permission import PermissionResponse
from app.services.base import ServiceBase


class ServicePermission(ServiceBase[Permission, BaseModel, BaseModel, PermissionResponse]):
    """Permission service (read-only: expose only get/list in the routes)."""

    def __init__(self, db: Session) -> None:
        self.permissions = PermissionRepository(db)
        super().__init__(db, self.permissions, PermissionResponse)

    def get_by_action(
        self,
        action: EnumPermissionAction,
        include_deleted: bool = False,
    ) -> list[PermissionResponse]:
        found = self._execute_database_operation(
            "get_by_action",
            lambda: self.permissions.find_by_action(
                action,
                include_deleted=include_deleted,
            ),
        )

        return [self._to_dto(permission) for permission in found]

    def sync_with_enum(self) -> None:
        """Ensures every enum value exists in the DB (idempotent)."""

        def synchronize() -> None:
            existing = self.permissions.find_all_actions()

            for action in EnumPermissionAction:
                if action not in existing:
                    self.permissions.save(
                        Permission(
                            name=action.value,
                            action=action,
                            resource=action.resource,
                        )
                    )

        self._execute_database_operation("sync_with_enum", synchronize)
