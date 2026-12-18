"""Record ORM changes in the same transaction as the affected entities."""

from sqlalchemy import event, inspect
from sqlalchemy.orm import Session

from app.models.item import Item
from app.models.permission import Permission
from app.models.role import Role
from app.models.user import User
from app.services.audit_service import AuditService


@event.listens_for(Session, "before_flush")
def capture_audit_changes(session: Session, flush_context, instances) -> None:
    entities = []
    links = {}
    deleted = set(session.deleted)
    new = set(session.new)
    candidates = new | set(session.dirty) | deleted

    def add_link(kind, left, right, operation):
        links[(kind, id(left), id(right), operation)] = (kind, left, right, operation)

    for obj in candidates:
        if not isinstance(obj, (User, Role, Permission, Item)):
            continue
        state = inspect(obj)
        if obj in deleted:
            operation = "hard_delete"
        elif obj in new:
            operation = "create"
        else:
            deleted_history = state.attrs.deleted_at.history
            if deleted_history.has_changes():
                operation = "soft_delete" if obj.deleted_at is not None else "restore"
            elif isinstance(obj, Item) and state.attrs.status.history.has_changes():
                operation = "reset_to_draft" if obj.status.value == "draft" else obj.status.value
            else:
                operation = "update"
        if obj in new or obj in deleted or session.is_modified(obj, include_collections=False):
            entities.append((obj, operation))

        relations = []
        if isinstance(obj, User):
            relations.append(("user_role", obj, state.attrs.roles.history, False))
        elif isinstance(obj, Role):
            relations.append(("user_role", obj, state.attrs.users.history, True))
            relations.append(("role_permission", obj, state.attrs.permissions.history, False))
        elif isinstance(obj, Permission):
            relations.append(("role_permission", obj, state.attrs.roles.history, True))

        for kind, owner, history, reverse in relations:
            for other in history.added:
                left, right = (other, owner) if reverse else (owner, other)
                add_link(kind, left, right, "assign")
            for other in history.deleted:
                left, right = (other, owner) if reverse else (owner, other)
                add_link(kind, left, right, "remove")

        if obj in deleted:
            if isinstance(obj, User):
                for role in obj.roles:
                    add_link("user_role", obj, role, "remove")
            elif isinstance(obj, Role):
                for user in obj.users:
                    add_link("user_role", user, obj, "remove")
                for permission in obj.permissions:
                    add_link("role_permission", obj, permission, "remove")
            elif isinstance(obj, Permission):
                for role in obj.roles:
                    add_link("role_permission", role, obj, "remove")

    session.info["_audit_pending"] = (entities, list(links.values()))


@event.listens_for(Session, "after_flush_postexec")
def persist_audit_changes(session: Session, flush_context) -> None:
    entities, links = session.info.pop("_audit_pending", ([], []))
    for entity, operation in entities:
        if isinstance(entity, User):
            AuditService.audit_user(session, entity, operation)
        elif isinstance(entity, Role):
            AuditService.audit_role(session, entity, operation)
        elif isinstance(entity, Permission):
            AuditService.audit_permission(session, entity, operation)
        else:
            AuditService.audit_item(session, entity, operation)
    for kind, left, right, operation in links:
        if kind == "user_role":
            AuditService.audit_user_role_assignment(session, left.id, right.id, operation=operation)
        else:
            AuditService.audit_role_permission_assignment(
                session, left.id, right.id, operation=operation
            )


@event.listens_for(Session, "after_soft_rollback")
def clear_audit_changes(session: Session, previous_transaction) -> None:
    session.info.pop("_audit_pending", None)
