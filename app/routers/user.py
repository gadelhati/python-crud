# app/routers/user.py - Router for handling user-related endpoints
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Request, status

from app.config import settings
from app.dependencies import (
    AdminUser,
    DbSession,
    require_permission,
    require_self_or_permission,
)
from app.enum.permission_action import EnumPermissionAction
from app.models.audit import UserAudit, UserRolesAudit
from app.models.user import User
from app.rate_limit import limiter
from app.schemas.audit import UserHistory, UserRoleHistory
from app.schemas.base import PaginatedResponse
from app.schemas.listing import UserListQuery
from app.schemas.user import (
    UserCreateRequest,
    UserResponse,
    UserResponseAudit,
    UserRolesUpdateRequest,
    UserUpdateRequest,
)
from app.services.audit_service import AuditService
from app.services.password_reset import ServicePasswordReset
from app.services.user import ServiceUser

user = APIRouter(prefix="/user", tags=["User"])


@user.get("/audit/{user_id}/history", response_model=PaginatedResponse[UserHistory])
def user_history(
    user_id: UUID,
    _: AdminUser,
    db: DbSession,
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
):
    return AuditService.list_history(db, UserAudit, UserAudit.user_id, user_id, page, limit)


@user.get("/audit/{user_id}/roles/history", response_model=PaginatedResponse[UserRoleHistory])
def user_role_history(
    user_id: UUID,
    _: AdminUser,
    db: DbSession,
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
):
    return AuditService.list_history(
        db, UserRolesAudit, UserRolesAudit.user_id, user_id, page, limit
    )


@user.get("/audit", response_model=PaginatedResponse[UserResponseAudit])
def find_all_audit(
    _: AdminUser,
    db: DbSession,
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
):
    return ServiceUser(db).list_audit(UserResponseAudit, page=page, limit=limit)


@user.get("/audit/{user_id}", response_model=UserResponseAudit)
def find_by_id_audit(
    user_id: UUID,
    _: AdminUser,
    db: DbSession,
):
    return ServiceUser(db).get_audit(user_id, UserResponseAudit)


@user.post("", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def create(
    request: UserCreateRequest,
    db: DbSession,
    current_user: Annotated[User, Depends(require_permission(EnumPermissionAction.CREATE_USER))],
):
    return ServiceUser(db).create(request, current_user_id=current_user.id)


@user.get("", response_model=PaginatedResponse[UserResponse])
def find_all(
    _: Annotated[User, Depends(require_permission(EnumPermissionAction.READ_USER))],
    db: DbSession,
    options: Annotated[UserListQuery, Query()],
):
    return ServiceUser(db).list(query_options=options)


@user.get("/{user_id}", response_model=UserResponse)
def find_by_id(
    user_id: UUID,
    _: Annotated[User, Depends(require_self_or_permission(EnumPermissionAction.READ_USER))],
    db: DbSession,
):
    return ServiceUser(db).get(user_id)


@user.put("/{user_id}", response_model=UserResponse)
def update(
    user_id: UUID,
    request: UserUpdateRequest,
    current_user: Annotated[
        User, Depends(require_self_or_permission(EnumPermissionAction.UPDATE_USER))
    ],
    db: DbSession,
):
    return ServiceUser(db).update(
        user_id,
        request,
        current_user_id=current_user.id,
    )


@user.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_by_id(
    user_id: UUID,
    current_user: Annotated[
        User, Depends(require_self_or_permission(EnumPermissionAction.DELETE_USER))
    ],
    db: DbSession,
):
    ServiceUser(db).soft_delete(user_id, current_user_id=current_user.id)


@user.delete("/{user_id}/hard", status_code=status.HTTP_204_NO_CONTENT)
def hard_delete_by_id(user_id: UUID, current_user: AdminUser, db: DbSession):
    if current_user.id == user_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Administradores não podem excluir a própria conta permanentemente.",
        )
    ServiceUser(db).delete(user_id)


@user.patch("/{user_id}/restore", response_model=UserResponse)
def restore_by_id(user_id: UUID, current_user: AdminUser, db: DbSession):
    return ServiceUser(db).restore(user_id, current_user_id=current_user.id)


@user.get("/{user_id}/security")
def get_security_status(user_id: UUID, _: AdminUser, db: DbSession):
    return ServiceUser(db).get_security_status(user_id)


@user.post("/{user_id}/password-reset", status_code=status.HTTP_202_ACCEPTED)
@limiter.limit(settings.rate_limit_password_reset)
def request_user_password_reset(
    request: Request,
    user_id: UUID,
    background_tasks: BackgroundTasks,
    _: AdminUser,
    db: DbSession,
) -> dict[str, str]:
    service = ServicePasswordReset(db)
    email_data = service.request_reset_for_user(user_id)
    if email_data is not None:
        db.commit()
        background_tasks.add_task(service.send_reset_email, *email_data)
    return {"message": service.generic_response}


@user.patch("/{user_id}/unlock", status_code=status.HTTP_204_NO_CONTENT)
def unlock_account(user_id: UUID, current_user: AdminUser, db: DbSession):
    ServiceUser(db).unlock_account(user_id, current_user_id=current_user.id)


@user.put("/{user_id}/roles", response_model=UserResponse)
def update_roles(
    user_id: UUID,
    request: UserRolesUpdateRequest,
    current_user: Annotated[User, Depends(require_permission(EnumPermissionAction.UPDATE_USER))],
    db: DbSession,
):
    return ServiceUser(db).update_roles(
        user_id,
        request.role_ids,
        expected_version=request.version_id,
        current_user_id=current_user.id,
    )
