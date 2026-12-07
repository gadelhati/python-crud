# app/repositories/audit_mixin.py - Compatibility helpers for audited entities
from sqlalchemy.orm import Session

from app.models.permission import Permission
from app.models.role import Role
from app.models.user import User
from app.services import audit_events  # noqa: F401


class AuditRepositoryMixin:
    """Compatibility helpers; session events record changes on flush."""

    @staticmethod
    def create_user_with_audit(db: Session, user: User) -> User:
        """Create a user and automatically audit it."""
        db.add(user)
        db.flush()
        return user

    @staticmethod
    def create_role_with_audit(db: Session, role: Role) -> Role:
        """Create a role and automatically audit it."""
        db.add(role)
        db.flush()
        return role

    @staticmethod
    def create_permission_with_audit(db: Session, permission: Permission) -> Permission:
        """Create a permission and automatically audit it."""
        db.add(permission)
        db.flush()
        return permission

    @staticmethod
    def update_user_with_audit(db: Session, user: User) -> User:
        """Update a user and automatically audit it."""
        db.flush()
        return user

    @staticmethod
    def update_role_with_audit(db: Session, role: Role) -> Role:
        """Update a role and automatically audit it."""
        db.flush()
        return role

    @staticmethod
    def update_permission_with_audit(db: Session, permission: Permission) -> Permission:
        """Update a permission and automatically audit it."""
        db.flush()
        return permission
