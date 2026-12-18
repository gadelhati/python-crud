# app/services/role.py - Service for handling role-related business logic
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.permission import Permission
from app.models.role import Role
from app.repositories.permission import PermissionRepository
from app.repositories.role import RoleRepository
from app.schemas.role import RoleRequest, RoleResponse, RoleUpdateRequest
from app.services.base import ServiceBase, ServiceError
from app.services.permission_policy import PermissionPolicy
from app.services.role_hierarchy import ROLE_HIERARCHY, ROLE_PERMISSIONS
from app.validations.role import RoleValidation


class ServiceRole(ServiceBase[Role, RoleRequest, RoleUpdateRequest, RoleResponse]):
    """Role service with role-specific rules."""

    def __init__(self, db: Session) -> None:
        self.roles = RoleRepository(db)
        self.permissions = PermissionRepository(db)
        super().__init__(db, self.roles, RoleResponse)

    def _resolve_permissions(self, permission_ids: list[UUID]) -> list:
        self._validate_ids(permission_ids, RoleValidation.MAX_PERMISSIONS_PER_ROLE, "permissions")
        permissions = self.permissions.find_by_ids(permission_ids)
        self._check_found(permissions, permission_ids, "permissions")
        return list(permissions)

    def create(
        self,
        dto: RoleRequest,
        current_user_id: UUID | None = None,
    ) -> RoleResponse:
        if dto.name.casefold() in ROLE_HIERARCHY:
            raise ServiceError(
                "Built-in role names are reserved",
                code="invalid_operation",
            )

        if self.roles.find_by_name(dto.name, include_deleted=True) is not None:
            raise ServiceError(
                f"Role with name '{dto.name}' already exists",
                code="conflict",
            )

        if dto.is_default:
            PermissionPolicy.ensure_can_change_default_status(
                self.db,
                current_user_id,
            )

        permissions = self._resolve_permissions(dto.permission_ids) if dto.permission_ids else []

        PermissionPolicy.ensure_can_grant_permissions(
            self.db,
            current_user_id,
            permissions,
        )

        data = dto.model_dump(exclude_unset=True, exclude={"permission_ids"})
        role = Role(**data, permissions=permissions)

        self._stamp(role, current_user_id, created=True)
        self.roles.save(role)

        return self._to_dto(role)

    def update(
        self,
        id: UUID,
        dto: RoleUpdateRequest,
        expected_version: int,
        current_user_id: UUID,
    ) -> RoleResponse:
        role = self._get_or_404(id)
        self._check_expected_version(role, expected_version)

        PermissionPolicy.ensure_can_manage_role(
            self.db,
            current_user_id,
            role,
        )

        data = dto.model_dump(exclude_unset=True, exclude={"permission_ids"})

        if "is_default" in data and data["is_default"] != role.is_default:
            PermissionPolicy.ensure_can_change_default_status(
                self.db,
                current_user_id,
            )

        if "name" in data and data["name"].casefold() in ROLE_HIERARCHY:
            raise ServiceError(
                "Built-in role names are reserved",
                code="invalid_operation",
            )

        if (
            "name" in data
            and data["name"] != role.name
            and self.roles.find_by_name(data["name"], include_deleted=True) is not None
        ):
            raise ServiceError(
                f"Role with name '{data['name']}' already exists",
                code="conflict",
            )

        if "permission_ids" in dto.model_fields_set:
            permissions = (
                self._resolve_permissions(dto.permission_ids) if dto.permission_ids else []
            )

            PermissionPolicy.ensure_can_grant_permissions(
                self.db,
                current_user_id,
                permissions,
            )

            role.permissions = permissions

        for field, value in data.items():
            setattr(role, field, value)

        self._stamp(role, current_user_id)
        self._execute_database_operation(
            "update",
            lambda: self.roles.save(role),
        )

        return self._to_dto(role)

    def delete(
        self,
        id: UUID,
        current_user_id: UUID | None = None,
    ) -> bool:
        role = self._get_or_404(id, include_deleted=True)

        PermissionPolicy.ensure_can_manage_role(
            self.db,
            current_user_id,
            role,
        )

        return super().delete(id)

    def soft_delete(
        self,
        id: UUID,
        current_user_id: UUID | None = None,
    ) -> bool:
        role = self._get_or_404(id)

        PermissionPolicy.ensure_can_manage_role(
            self.db,
            current_user_id,
            role,
        )

        return super().soft_delete(id, current_user_id)

    def get_default_roles(self, include_deleted: bool = False) -> list[RoleResponse]:
        return [self._to_dto(r) for r in self.roles.find_defaults(include_deleted=include_deleted)]

    def sync_hierarchy(self) -> None:
        """Provision the built-in roles and their direct permissions idempotently."""

        def synchronize() -> None:
            for role_name in ROLE_HIERARCHY:
                role = self.roles.find_by_name(role_name, include_deleted=True)
                if role is None:
                    role = Role(
                        name=role_name,
                        description=f"Built-in {role_name} role",
                        is_default=role_name == "viewer",
                        is_system=True,
                    )
                    self.db.add(role)
                    self.db.flush()
                elif not role.is_system and (
                    role_name != "viewer"
                    or any(
                        permission.action not in ROLE_PERMISSIONS["viewer"]
                        for permission in role.permissions
                    )
                ):
                    raise ServiceError(
                        f"Role name '{role_name}' is reserved for the built-in hierarchy",
                        code="conflict",
                    )

                if role.deleted_at is not None:
                    role.deleted_at = None
                    role.deleted_by = None
                role.is_system = True
                role.is_default = role_name == "viewer"

                expected_actions = ROLE_PERMISSIONS[role_name]
                unexpected_actions = {
                    permission.action
                    for permission in role.permissions
                    if permission.action not in expected_actions
                }
                if unexpected_actions:
                    raise ServiceError(
                        f"Built-in role '{role_name}' has permissions outside its hierarchy",
                        code="conflict",
                    )

                for action in expected_actions:
                    permission = self.db.scalar(
                        select(Permission).where(Permission.action == action)
                    )
                    if permission is None:
                        permission = Permission(
                            name=action.value,
                            action=action,
                            resource=action.resource,
                        )
                        self.db.add(permission)
                        self.db.flush()
                    if permission not in role.permissions:
                        role.permissions.append(permission)

            self.db.flush()

        self._execute_database_operation("sync_hierarchy", synchronize)

    def update_permissions(
        self,
        role_id: UUID,
        permission_ids: list[UUID],
        expected_version: int,
        current_user_id: UUID | None = None,
    ) -> RoleResponse:
        role = self._get_or_404(role_id)
        self._check_expected_version(role, expected_version)

        PermissionPolicy.ensure_can_manage_role(
            self.db,
            current_user_id,
            role,
        )

        permissions = self._resolve_permissions(permission_ids)

        PermissionPolicy.ensure_can_grant_permissions(
            self.db,
            current_user_id,
            permissions,
        )

        role.permissions = permissions
        self._stamp(role, current_user_id)
        self._execute_database_operation(
            "update",
            lambda: self.roles.save(role),
        )

        return self._to_dto(role)
