from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status

from app.dependencies import AdminUser, DbSession, require_permission
from app.enum.item_status import ItemStatus
from app.enum.permission_action import EnumPermissionAction
from app.models.item_audit import ItemAudit
from app.models.user import User
from app.schemas.base import PaginatedResponse
from app.schemas.item import (
    ItemCreateRequest,
    ItemHistory,
    ItemResponse,
    ItemResponseAudit,
    ItemTransitionRequest,
    ItemUpdateRequest,
)
from app.schemas.item_list import ItemListQuery
from app.services.audit_service import AuditService
from app.services.item import ServiceItem

item = APIRouter(prefix="/item", tags=["Item"])


@item.get("/audit/{item_id}/history", response_model=PaginatedResponse[ItemHistory])
def item_history(
    item_id: UUID,
    _: AdminUser,
    db: DbSession,
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
):
    return AuditService.list_history(db, ItemAudit, ItemAudit.item_id, item_id, page, limit)


@item.get("/audit", response_model=PaginatedResponse[ItemResponseAudit])
def find_all_audit(
    _: AdminUser,
    db: DbSession,
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
):
    return ServiceItem(db).list_audit(ItemResponseAudit, page=page, limit=limit)


@item.get("/audit/{item_id}", response_model=ItemResponseAudit)
def find_by_id_audit(item_id: UUID, _: AdminUser, db: DbSession):
    return ServiceItem(db).get_audit(item_id, ItemResponseAudit)


@item.post("", response_model=ItemResponse, status_code=status.HTTP_201_CREATED)
def create(
    request: ItemCreateRequest,
    current_user: Annotated[User, Depends(require_permission(EnumPermissionAction.CREATE_ITEM))],
    db: DbSession,
):
    return ServiceItem(db).create(request, current_user_id=current_user.id)


@item.get("", response_model=PaginatedResponse[ItemResponse])
def find_all(
    _: Annotated[User, Depends(require_permission(EnumPermissionAction.READ_ITEM))],
    db: DbSession,
    options: Annotated[ItemListQuery, Query()],
):
    return ServiceItem(db).list(query_options=options)


@item.get("/{item_id}", response_model=ItemResponse)
def find_by_id(
    item_id: UUID,
    _: Annotated[User, Depends(require_permission(EnumPermissionAction.READ_ITEM))],
    db: DbSession,
):
    return ServiceItem(db).get(item_id)


@item.put("/{item_id}", response_model=ItemResponse)
def update(
    item_id: UUID,
    request: ItemUpdateRequest,
    current_user: Annotated[User, Depends(require_permission(EnumPermissionAction.UPDATE_ITEM))],
    db: DbSession,
):
    return ServiceItem(db).update(item_id, request, current_user_id=current_user.id)


@item.post("/{item_id}/done", response_model=ItemResponse)
def mark_done(
    item_id: UUID,
    request: ItemTransitionRequest,
    current_user: Annotated[User, Depends(require_permission(EnumPermissionAction.DO_ITEM))],
    db: DbSession,
):
    return ServiceItem(db).transition(item_id, ItemStatus.DONE, request.version_id, current_user.id)


@item.post("/{item_id}/verify", response_model=ItemResponse)
def verify(
    item_id: UUID,
    request: ItemTransitionRequest,
    current_user: Annotated[User, Depends(require_permission(EnumPermissionAction.VERIFY_ITEM))],
    db: DbSession,
):
    return ServiceItem(db).transition(
        item_id, ItemStatus.VERIFIED, request.version_id, current_user.id
    )


@item.post("/{item_id}/review", response_model=ItemResponse)
def review(
    item_id: UUID,
    request: ItemTransitionRequest,
    current_user: Annotated[User, Depends(require_permission(EnumPermissionAction.REVIEW_ITEM))],
    db: DbSession,
):
    return ServiceItem(db).transition(
        item_id, ItemStatus.REVIEWED, request.version_id, current_user.id
    )


@item.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_by_id(
    item_id: UUID,
    current_user: Annotated[User, Depends(require_permission(EnumPermissionAction.DELETE_ITEM))],
    db: DbSession,
):
    ServiceItem(db).soft_delete(item_id, current_user_id=current_user.id)


@item.delete("/{item_id}/hard", status_code=status.HTTP_204_NO_CONTENT)
def hard_delete_by_id(item_id: UUID, _: AdminUser, db: DbSession):
    ServiceItem(db).delete(item_id)


@item.patch("/{item_id}/restore", response_model=ItemResponse)
def restore_by_id(
    item_id: UUID,
    current_user: Annotated[User, Depends(require_permission(EnumPermissionAction.UPDATE_ITEM))],
    db: DbSession,
):
    return ServiceItem(db).restore(item_id, current_user_id=current_user.id)
