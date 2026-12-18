"""Rename Item workflow permissions to match their stages.

Revision ID: f2a6c9138b47
Revises: e1f4b830d6a2
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "f2a6c9138b47"
down_revision: str | Sequence[str] | None = "e1f4b830d6a2"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _rename_permission(
    connection: sa.Connection,
    permissions: sa.Table,
    role_permissions: sa.Table,
    old_action: str,
    new_action: str,
) -> None:
    new_id = connection.execute(
        sa.select(permissions.c.id).where(
            permissions.c.action == sa.literal_column(f"'{new_action}'")
        )
    ).scalar_one_or_none()
    old_ids = (
        connection.execute(
            sa.select(permissions.c.id).where(
                permissions.c.action == sa.literal_column(f"'{old_action}'")
            )
        )
        .scalars()
        .all()
    )

    for old_id in old_ids:
        if new_id is None:
            connection.execute(
                sa.update(permissions)
                .where(permissions.c.id == old_id)
                .values(name=new_action, action=sa.literal_column(f"'{new_action}'"))
            )
            new_id = old_id
            continue

        role_ids = (
            connection.execute(
                sa.select(role_permissions.c.role_id).where(
                    role_permissions.c.permission_id == old_id
                )
            )
            .scalars()
            .all()
        )
        for role_id in role_ids:
            assigned = connection.execute(
                sa.select(role_permissions.c.role_id).where(
                    role_permissions.c.role_id == role_id,
                    role_permissions.c.permission_id == new_id,
                )
            ).first()
            if assigned is None:
                connection.execute(
                    sa.insert(role_permissions).values(role_id=role_id, permission_id=new_id)
                )

        connection.execute(
            sa.delete(role_permissions).where(role_permissions.c.permission_id == old_id)
        )
        connection.execute(sa.delete(permissions).where(permissions.c.id == old_id))


def upgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        with op.get_context().autocommit_block():
            op.execute("ALTER TYPE enum_permission_action ADD VALUE IF NOT EXISTS 'do:item'")
            op.execute("ALTER TYPE enum_permission_action ADD VALUE IF NOT EXISTS 'review:item'")

    connection = op.get_bind()
    permissions = sa.table(
        "permissions",
        sa.column("id", sa.Uuid()),
        sa.column("name", sa.String()),
        sa.column("action", sa.String()),
    )
    role_permissions = sa.table(
        "role_permissions",
        sa.column("role_id", sa.Uuid()),
        sa.column("permission_id", sa.Uuid()),
    )

    _rename_permission(
        connection,
        permissions,
        role_permissions,
        "submit:item",
        "do:item",
    )
    _rename_permission(
        connection,
        permissions,
        role_permissions,
        "approve:item",
        "review:item",
    )


def downgrade() -> None:
    connection = op.get_bind()
    connection.execute(
        sa.text("UPDATE permission_aud SET action = 'submit:item' WHERE action = 'do:item'")
    )
    connection.execute(
        sa.text("UPDATE permission_aud SET action = 'approve:item' WHERE action = 'review:item'")
    )

    permissions = sa.table(
        "permissions",
        sa.column("id", sa.Uuid()),
        sa.column("name", sa.String()),
        sa.column("action", sa.String()),
    )
    role_permissions = sa.table(
        "role_permissions",
        sa.column("role_id", sa.Uuid()),
        sa.column("permission_id", sa.Uuid()),
    )

    _rename_permission(connection, permissions, role_permissions, "do:item", "submit:item")
    _rename_permission(connection, permissions, role_permissions, "review:item", "approve:item")
