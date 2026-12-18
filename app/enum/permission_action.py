# app/enum - Enum for permission actions
from enum import StrEnum


class EnumPermissionAction(StrEnum):
    """Enum for permission actions"""

    CREATE_USER = "create:user"
    READ_USER = "read:user"
    UPDATE_USER = "update:user"
    DELETE_USER = "delete:user"

    CREATE_ROLE = "create:role"
    READ_ROLE = "read:role"
    UPDATE_ROLE = "update:role"
    DELETE_ROLE = "delete:role"

    CREATE_PERMISSION = "create:permission"
    READ_PERMISSION = "read:permission"
    UPDATE_PERMISSION = "update:permission"
    DELETE_PERMISSION = "delete:permission"

    CREATE_ITEM = "create:item"
    READ_ITEM = "read:item"
    UPDATE_ITEM = "update:item"
    DELETE_ITEM = "delete:item"
    DO_ITEM = "do:item"
    VERIFY_ITEM = "verify:item"
    REVIEW_ITEM = "review:item"

    @property
    def resource(self) -> str:
        """Return the managed entity named by this permission."""
        return self.value.partition(":")[2]
