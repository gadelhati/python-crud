# app/routers/permission.py - Router for handling permission-related endpoints (read-only)
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status

from app.dependencies import AdminUser, DbSession, require_permission
from app.enum.permission_action import EnumPermissionAction
from app.models.audit import PermissionAudit
from app.models.user import User
from app.schemas.audit import PermissionHistory
from app.schemas.base import PaginatedResponse
from app.schemas.listing import PermissionListQuery
from app.schemas.permission import PermissionResponse, PermissionResponseAudit
from app.services.audit_service import AuditService
from app.services.permission import ServicePermission

permission = APIRouter(prefix="/permission", tags=["Permission"])


@permission.get(
    "/audit/{permission_id}/history", response_model=PaginatedResponse[PermissionHistory]
)
def permission_history(
    permission_id: UUID,
    _: AdminUser,
    db: DbSession,
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
):
    return AuditService.list_history(
        db, PermissionAudit, PermissionAudit.permission_id, permission_id, page, limit
    )


@permission.get("/audit", response_model=PaginatedResponse[PermissionResponseAudit])
def find_all_audit(
    _: AdminUser,
    db: DbSession,
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
):
    return ServicePermission(db).list_audit(PermissionResponseAudit, page=page, limit=limit)


@permission.get("/audit/{permission_id}", response_model=PermissionResponseAudit)
def find_by_id_audit(
    permission_id: UUID,
    _: AdminUser,
    db: DbSession,
):
    return ServicePermission(db).get_audit(permission_id, PermissionResponseAudit)


@permission.get("", response_model=PaginatedResponse[PermissionResponse])
def find_all(
    _: Annotated[User, Depends(require_permission(EnumPermissionAction.READ_PERMISSION))],
    db: DbSession,
    options: Annotated[PermissionListQuery, Query()],
):
    return ServicePermission(db).list(query_options=options)


@permission.get("/by-action/{action}", response_model=list[PermissionResponse])
def find_by_action(
    action: EnumPermissionAction,
    _: Annotated[User, Depends(require_permission(EnumPermissionAction.READ_PERMISSION))],
    db: DbSession,
):
    return ServicePermission(db).get_by_action(action)


@permission.get("/{permission_id}", response_model=PermissionResponse)
def find_by_id(
    permission_id: UUID,
    _: Annotated[User, Depends(require_permission(EnumPermissionAction.READ_PERMISSION))],
    db: DbSession,
):
    return ServicePermission(db).get(permission_id)


@permission.post("/sync", status_code=status.HTTP_204_NO_CONTENT)
def sync_permissions(_: AdminUser, db: DbSession):
    ServicePermission(db).sync_with_enum()
