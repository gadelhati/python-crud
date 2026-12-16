"""Add resource to permissions and their audit snapshots.

Revision ID: f83b20a9d641
Revises: b7d6a910c224
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "f83b20a9d641"
down_revision: str | Sequence[str] | None = "b7d6a910c224"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _backfill_resource(table_name: str, *, nullable: bool) -> None:
    connection = op.get_bind()
    table = sa.table(
        table_name,
        sa.column("id", sa.Uuid()),
        sa.column("action", sa.String()),
        sa.column("resource", sa.String()),
    )
    rows = connection.execute(sa.select(table.c.id, table.c.action))

    for row_id, action in rows:
        if action is None:
            if not nullable:
                raise RuntimeError(f"Cannot migrate {table_name}: permission action is missing.")
            continue

        resource = action.partition(":")[2]
        if not resource:
            raise RuntimeError(f"Cannot migrate {table_name}: invalid permission action.")

        connection.execute(sa.update(table).where(table.c.id == row_id).values(resource=resource))


def upgrade() -> None:
    op.add_column(
        "permissions",
        sa.Column("resource", sa.String(length=32), nullable=True),
    )
    op.add_column(
        "permission_aud",
        sa.Column("resource", sa.String(length=32), nullable=True),
    )

    _backfill_resource("permissions", nullable=False)
    _backfill_resource("permission_aud", nullable=True)

    with op.batch_alter_table("permissions") as batch_op:
        batch_op.alter_column("resource", existing_type=sa.String(length=32), nullable=False)
    op.create_index("ix_permissions_resource", "permissions", ["resource"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_permissions_resource", table_name="permissions")
    with op.batch_alter_table("permission_aud") as batch_op:
        batch_op.drop_column("resource")
    with op.batch_alter_table("permissions") as batch_op:
        batch_op.drop_column("resource")
