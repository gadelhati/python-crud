from app.enum.permission_action import EnumPermissionAction
from app.models.role import Role

ROLE_HIERARCHY = ("viewer", "operator", "verifier", "reviewer", "admin")

ROLE_PERMISSIONS = {
    "viewer": {
        EnumPermissionAction.READ_USER,
        EnumPermissionAction.READ_ROLE,
        EnumPermissionAction.READ_ITEM,
    },
    "operator": {
        EnumPermissionAction.CREATE_ITEM,
        EnumPermissionAction.UPDATE_ITEM,
        EnumPermissionAction.DO_ITEM,
    },
    "verifier": {EnumPermissionAction.VERIFY_ITEM},
    "reviewer": {
        EnumPermissionAction.REVIEW_ITEM,
        EnumPermissionAction.READ_PERMISSION,
    },
    "admin": set(),
}


def effective_permissions(roles: list[Role]) -> set[EnumPermissionAction]:
    """Return direct and inherited permissions from non-deleted roles."""
    active_roles = [role for role in roles if role.deleted_at is None]
    assigned_names = {role.name for role in active_roles}
    inherited_names = {
        ancestor
        for role_name in assigned_names
        if role_name in ROLE_HIERARCHY
        for ancestor in ROLE_HIERARCHY[: ROLE_HIERARCHY.index(role_name) + 1]
    }

    return {
        permission.action
        for role in active_roles
        if role.name not in ROLE_HIERARCHY or role.name in inherited_names
        for permission in role.permissions
    } | {permission for role_name in inherited_names for permission in ROLE_PERMISSIONS[role_name]}
