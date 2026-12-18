"""Replace Item execute permission and remove unused generic execute actions.

Revision ID: e1f4b830d6a2
Revises: c4d7a928e106
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "e1f4b830d6a2"
down_revision: str | Sequence[str] | None = "c4d7a928e106"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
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

    submit_id = connection.execute(
        sa.select(permissions.c.id).where(
            permissions.c.action == sa.literal_column("'submit:item'")
        )
    ).scalar_one_or_none()
    execute_item_action_exists = connection.dialect.name != "postgresql" or (
        connection.execute(
            sa.text(
                """
                SELECT EXISTS (
                    SELECT 1
                    FROM pg_enum
                    WHERE pg_enum.enumtypid = to_regtype('enum_permission_action')
                      AND pg_enum.enumlabel = 'execute:item'
                )
                """
            )
        ).scalar_one()
    )
    execute_item_ids = []
    if execute_item_action_exists:
        execute_item_ids = (
            connection.execute(
                sa.select(permissions.c.id).where(
                    permissions.c.action == sa.literal_column("'execute:item'")
                )
            )
            .scalars()
            .all()
        )

    for execute_item_id in execute_item_ids:
        if submit_id is None:
            connection.execute(
                sa.update(permissions)
                .where(permissions.c.id == execute_item_id)
                .values(name="submit:item", action=sa.literal_column("'submit:item'"))
            )
            submit_id = execute_item_id
            continue

        assignments = (
            connection.execute(
                sa.select(role_permissions.c.role_id).where(
                    role_permissions.c.permission_id == execute_item_id
                )
            )
            .scalars()
            .all()
        )
        for role_id in assignments:
            already_assigned = connection.execute(
                sa.select(role_permissions.c.role_id).where(
                    role_permissions.c.role_id == role_id,
                    role_permissions.c.permission_id == submit_id,
                )
            ).first()
            if already_assigned is None:
                connection.execute(
                    sa.insert(role_permissions).values(
                        role_id=role_id,
                        permission_id=submit_id,
                    )
                )
        connection.execute(
            sa.delete(role_permissions).where(role_permissions.c.permission_id == execute_item_id)
        )
        connection.execute(sa.delete(permissions).where(permissions.c.id == execute_item_id))

    connection.execute(
        sa.text(
            "DELETE FROM role_permissions "
            "WHERE permission_id IN ("
            "SELECT id FROM permissions "
            "WHERE action IN ('execute:user', 'execute:role', 'execute:permission')"
            ")"
        )
    )
    connection.execute(
        sa.text(
            "DELETE FROM permissions "
            "WHERE action IN ('execute:user', 'execute:role', 'execute:permission')"
        )
    )


def downgrade() -> None:
    """Legacy catalog permissions and role assignments are intentionally not restored."""
