# app/repositories/user_audit_example.py - Example repository with automatic auditing
"""
This is an example showing how session events audit repository operations.

In a real implementation, you would add these methods to your existing
repository classes (e.g., UserRepository, RoleRepository, etc.)
"""

from uuid import UUID

from sqlalchemy.orm import Session

from app.models.role import Role
from app.models.user import User
from app.repositories.audit_mixin import AuditRepositoryMixin
from app.services.password import hash_password


class UserRepositoryWithAudit(AuditRepositoryMixin):
    """Example user repository with automatic auditing."""

    @staticmethod
    def create_user_audit_example(
        db: Session,
        username: str,
        email: str,
        password: str,
        name: str | None = None,
    ) -> User:
        """Create a user with automatic audit trail.

        Example:
            user = UserRepositoryWithAudit.create_user_audit_example(
                db=db,
                username="john_doe",
                email="john@example.com",
                password="password123",
                name="John Doe"
            )
            db.commit()
        """
        user = User(
            username=username,
            email=email,
            password=hash_password(password),
            name=name,
        )
        return UserRepositoryWithAudit.create_user_with_audit(db, user)

    @staticmethod
    def update_user_audit_example(
        db: Session,
        user_id: UUID,
        email: str | None = None,
        name: str | None = None,
        is_active: bool | None = None,
    ) -> User | None:
        """Update a user with automatic audit trail.

        Example:
            user = UserRepositoryWithAudit.update_user_audit_example(
                db=db,
                user_id=user_id,
                email="newemail@example.com"
            )
            db.commit()
        """
        user = db.query(User).filter(User.id == user_id).first()
        if user is None:
            return None

        if email is not None:
            user.email = email
        if name is not None:
            user.name = name
        if is_active is not None:
            user.is_active = is_active

        return UserRepositoryWithAudit.update_user_with_audit(db, user)

    @staticmethod
    def assign_role_to_user_audit_example(db: Session, user_id: UUID, role_id: UUID) -> bool:
        """Assign a role to a user with automatic audit trail.

        Example:
            success = UserRepositoryWithAudit.assign_role_to_user_audit_example(
                db=db,
                user_id=user_id,
                role_id=role_id
            )
            db.commit()
        """
        user = db.query(User).filter(User.id == user_id).first()
        role = db.query(Role).filter(Role.id == role_id).first()

        if user is None or role is None:
            return False

        if role not in user.roles:
            user.roles.append(role)
            db.flush()
            return True

        return False
