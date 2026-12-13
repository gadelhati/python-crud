# app/routers/role.py - Router for handling role-related endpoints
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status

from app.dependencies import AdminUser, DbSession, require_permission
from app.enum.permission_action import EnumPermissionAction
from app.models.audit import RoleAudit, RolePermissionsAudit
from app.models.user import User
from app.schemas.audit import RoleHistory, RolePermissionHistory
from app.schemas.base import PaginatedResponse
from app.schemas.listing import RoleListQuery
from app.schemas.role import (
    RolePermissionsUpdateRequest,
    RoleRequest,
    RoleResponse,
    RoleResponseAudit,
    RoleUpdateRequest,
)
from app.services.audit_service import AuditService
from app.services.role import ServiceRole

role = APIRouter(prefix="/role", tags=["Role"])


@role.get("/audit/{role_id}/history", response_model=PaginatedResponse[RoleHistory])
def role_history(
    role_id: UUID,
    _: AdminUser,
    db: DbSession,
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
):
    return AuditService.list_history(db, RoleAudit, RoleAudit.role_id, role_id, page, limit)


@role.get(
    "/audit/{role_id}/permissions/history", response_model=PaginatedResponse[RolePermissionHistory]
)
def role_permission_history(
    role_id: UUID,
    _: AdminUser,
    db: DbSession,
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
):
    return AuditService.list_history(
        db, RolePermissionsAudit, RolePermissionsAudit.role_id, role_id, page, limit
    )


@role.get("/audit", response_model=PaginatedResponse[RoleResponseAudit])
def find_all_audit(
    _: AdminUser,
    db: DbSession,
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
):
    return ServiceRole(db).list_audit(RoleResponseAudit, page=page, limit=limit)


@role.get("/audit/{role_id}", response_model=RoleResponseAudit)
def find_by_id_audit(
    role_id: UUID,
    _: AdminUser,
    db: DbSession,
):
    return ServiceRole(db).get_audit(role_id, RoleResponseAudit)


@role.post("", response_model=RoleResponse, status_code=status.HTTP_201_CREATED)
def create(
    request: RoleRequest,
    current_user: Annotated[User, Depends(require_permission(EnumPermissionAction.CREATE_ROLE))],
    db: DbSession,
):
    return ServiceRole(db).create(request, current_user_id=current_user.id)


@role.get("", response_model=PaginatedResponse[RoleResponse])
def find_all(
    _: Annotated[User, Depends(require_permission(EnumPermissionAction.READ_ROLE))],
    db: DbSession,
    options: Annotated[RoleListQuery, Query()],
):
    return ServiceRole(db).list(query_options=options)


@role.get("/defaults", response_model=list[RoleResponse])
def find_defaults(
    _: Annotated[User, Depends(require_permission(EnumPermissionAction.READ_ROLE))],
    db: DbSession,
):
    return ServiceRole(db).get_default_roles()


@role.get("/{role_id}", response_model=RoleResponse)
def find_by_id(
    role_id: UUID,
    _: Annotated[User, Depends(require_permission(EnumPermissionAction.READ_ROLE))],
    db: DbSession,
):
    return ServiceRole(db).get(role_id)


@role.put("/{role_id}", response_model=RoleResponse)
def update(
    role_id: UUID,
    request: RoleUpdateRequest,
    current_user: Annotated[User, Depends(require_permission(EnumPermissionAction.UPDATE_ROLE))],
    db: DbSession,
):
    return ServiceRole(db).update(
        role_id,
        request,
        expected_version=request.version_id,
        current_user_id=current_user.id,
    )


@role.patch("/{role_id}/permissions", response_model=RoleResponse)
def update_permissions(
    role_id: UUID,
    request: RolePermissionsUpdateRequest,
    current_user: Annotated[User, Depends(require_permission(EnumPermissionAction.UPDATE_ROLE))],
    db: DbSession,
):
    return ServiceRole(db).update_permissions(
        role_id,
        request.permission_ids,
        expected_version=request.version_id,
        current_user_id=current_user.id,
    )


@role.delete("/{role_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_by_id(
    role_id: UUID,
    current_user: Annotated[User, Depends(require_permission(EnumPermissionAction.DELETE_ROLE))],
    db: DbSession,
):
    ServiceRole(db).soft_delete(role_id, current_user_id=current_user.id)


@role.delete("/{role_id}/hard", status_code=status.HTTP_204_NO_CONTENT)
def hard_delete_by_id(
    role_id: UUID,
    current_user: Annotated[User, Depends(require_permission(EnumPermissionAction.DELETE_ROLE))],
    db: DbSession,
):
    ServiceRole(db).delete(
        role_id,
        current_user_id=current_user.id,
    )


@role.patch("/{role_id}/restore", response_model=RoleResponse)
def restore_by_id(
    role_id: UUID,
    current_user: Annotated[User, Depends(require_permission(EnumPermissionAction.UPDATE_ROLE))],
    db: DbSession,
):
    return ServiceRole(db).restore(role_id, current_user_id=current_user.id)
