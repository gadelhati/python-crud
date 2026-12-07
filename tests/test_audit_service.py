# tests/test_audit_service.py - Tests for the audit service
from sqlalchemy.orm import Session

from app.enum.permission_action import EnumPermissionAction
from app.models import PermissionAudit, RoleAudit, UserAudit
from app.models.permission import Permission
from app.models.role import Role
from app.models.user import User
from app.repositories.audit_mixin import AuditRepositoryMixin
from app.services.audit_service import AuditService


def test_repository_mixin_does_not_duplicate_automatic_audit(db_session: Session) -> None:
    user = User(username="mixin_user", email="mixin@example.com", password="hashed_password")
    AuditRepositoryMixin.create_user_with_audit(db_session, user)
    db_session.commit()
    records = db_session.query(UserAudit).filter(UserAudit.user_id == user.id).all()
    assert len(records) == 1
    assert records[0].entity_audit.operation == "create"


def test_audit_user_creation(db_session: Session) -> None:
    """Test that audit record is created when a user is created."""
    user = User(
        username="test_user",
        email="test@example.com",
        password="hashed_password",
        first_name="Test",
        last_name="User",
    )
    db_session.add(user)
    db_session.flush()

    db_session.commit()

    audit_records = db_session.query(UserAudit).filter(UserAudit.user_id == user.id).all()
    assert len(audit_records) == 1

    record = audit_records[0]
    assert record.username == "test_user"
    assert record.email == "test@example.com"
    assert record.first_name == "Test"
    assert record.last_name == "User"
    assert record.version_id is not None
    assert record.record_timestamp is not None


def test_audit_role_creation(db_session: Session) -> None:
    """Test that audit record is created when a role is created."""
    role = Role(
        name="test_role",
        description="Test role description",
        is_default=False,
        is_system=False,
    )
    db_session.add(role)
    db_session.flush()

    db_session.commit()

    audit_records = db_session.query(RoleAudit).filter(RoleAudit.role_id == role.id).all()
    assert len(audit_records) == 1

    record = audit_records[0]
    assert record.name == "test_role"
    assert record.description == "Test role description"
    assert record.is_default is False
    assert record.is_system is False
    assert record.version_id is not None
    assert record.record_timestamp is not None


def test_audit_permission_creation(db_session: Session) -> None:
    """Test that audit record is created when a permission is created."""
    permission = Permission(
        name="test_permission",
        description="Test permission description",
        action=EnumPermissionAction.READ_USER,
    )
    db_session.add(permission)
    db_session.flush()

    db_session.commit()

    audit_records = (
        db_session.query(PermissionAudit)
        .filter(PermissionAudit.permission_id == permission.id)
        .all()
    )
    assert len(audit_records) == 1

    record = audit_records[0]
    assert record.name == "test_permission"
    assert record.description == "Test permission description"
    assert record.action == EnumPermissionAction.READ_USER
    assert record.version_id is not None
    assert record.record_timestamp is not None


def test_audit_multiple_versions(db_session: Session) -> None:
    """Test that multiple audit records can be created for the same entity."""
    user = User(
        username="versioned_user",
        email="versioned@example.com",
        password="hashed_password",
    )
    db_session.add(user)
    db_session.flush()

    user.email = "updated@example.com"
    db_session.flush()

    db_session.commit()

    audit_records = db_session.query(UserAudit).filter(UserAudit.user_id == user.id).all()
    assert len(audit_records) == 2

    version_ids = [record.version_id for record in audit_records]
    assert len(set(version_ids)) == 2  # Ensure all version IDs are unique


def test_audit_user_role_assignment(db_session: Session) -> None:
    """Test audit record for user-role assignment."""
    from app.models.audit import UserRolesAudit

    user = User(
        username="assigned_user",
        email="assigned@example.com",
        password="hashed_password",
    )
    role = Role(
        name="assigned_role",
        description="Test role",
        is_default=False,
        is_system=False,
    )
    db_session.add_all([user, role])
    db_session.flush()

    AuditService.audit_user_role_assignment(db_session, user.id, role.id)
    db_session.commit()

    audit_records = (
        db_session.query(UserRolesAudit)
        .filter(
            UserRolesAudit.user_id == user.id,
            UserRolesAudit.role_id == role.id,
        )
        .all()
    )
    assert len(audit_records) == 1

    record = audit_records[0]
    assert record.user_id == user.id
    assert record.role_id == role.id
    assert record.version_id is not None
    assert record.record_timestamp is not None


def test_audit_role_permission_assignment(db_session: Session) -> None:
    """Test audit record for role-permission assignment."""
    from uuid import uuid4

    from app.models.audit import RolePermissionsAudit

    suffix = uuid4().hex
    role = Role(
        name=f"perms_role_{suffix}",
        description="Test role",
        is_default=False,
        is_system=False,
    )
    permission = Permission(
        name=f"test_permission_{suffix}",
        description="Test permission",
        action=EnumPermissionAction.UPDATE_USER,
    )
    db_session.add_all([role, permission])
    db_session.flush()

    AuditService.audit_role_permission_assignment(db_session, role.id, permission.id)
    db_session.commit()

    audit_records = (
        db_session.query(RolePermissionsAudit)
        .filter(
            RolePermissionsAudit.role_id == role.id,
            RolePermissionsAudit.permission_id == permission.id,
        )
        .all()
    )
    assert len(audit_records) == 1

    record = audit_records[0]
    assert record.role_id == role.id
    assert record.permission_id == permission.id
    assert record.version_id is not None
    assert record.record_timestamp is not None
