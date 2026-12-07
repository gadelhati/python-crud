"""Preserve audit history and add a central entity record.

Revision ID: a129c5a78210
Revises: 2748f0da1089
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "a129c5a78210"
down_revision: str | Sequence[str] | None = "2748f0da1089"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_TABLES = {
    "user_aud": "user",
    "role_aud": "role",
    "permission_aud": "permission",
    "user_roles_aud": "user_role",
    "role_permissions_aud": "role_permission",
}
_NAMING = {"fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s"}


def upgrade() -> None:
    connection = op.get_bind()
    for column in ("id", "version_id"):
        union = " UNION ALL ".join(f"SELECT {column} AS value FROM {table}" for table in _TABLES)
        duplicate = connection.execute(
            sa.text(f"SELECT value FROM ({union}) AS records GROUP BY value HAVING COUNT(*) > 1")
        ).first()
        if duplicate:
            raise RuntimeError(f"Cannot migrate audit history: duplicate {column} values exist.")

    op.create_table(
        "entity_aud",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("revision_id", sa.Uuid(), nullable=False, unique=True),
        sa.Column("entity_type", sa.String(32), nullable=False),
        sa.Column("operation", sa.String(32), nullable=False),
        sa.Column("actor_id", sa.Uuid(), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_by", sa.Uuid(), nullable=True),
        sa.Column("updated_by", sa.Uuid(), nullable=True),
        sa.Column("deleted_by", sa.Uuid(), nullable=True),
        sa.Column("version_id", sa.Integer(), nullable=False, server_default="1"),
        sa.ForeignKeyConstraint(["created_by"], ["users.id"], name="fk_entity_aud_created_by"),
        sa.ForeignKeyConstraint(["updated_by"], ["users.id"], name="fk_entity_aud_updated_by"),
        sa.ForeignKeyConstraint(["deleted_by"], ["users.id"], name="fk_entity_aud_deleted_by"),
    )
    op.create_index("ix_entity_aud_entity_type", "entity_aud", ["entity_type"])
    inspector = sa.inspect(connection)
    for table, entity_type in _TABLES.items():
        connection.execute(
            sa.text(
                f"INSERT INTO entity_aud "
                f"(id, revision_id, entity_type, operation, created_at, updated_at, version_id) "
                f"SELECT id, version_id, :entity_type, 'snapshot', record_timestamp, "
                f"record_timestamp, 1 FROM {table}"
            ),
            {"entity_type": entity_type},
        )
        foreign_keys = inspector.get_foreign_keys(table)
        with op.batch_alter_table(table, naming_convention=_NAMING) as batch:
            for fk in foreign_keys:
                name = fk["name"] or (
                    f"fk_{table}_{fk['constrained_columns'][0]}_{fk['referred_table']}"
                )
                batch.drop_constraint(name, type_="foreignkey")
            batch.create_foreign_key(f"fk_{table}_id_entity_aud", "entity_aud", ["id"], ["id"])


def downgrade() -> None:
    references = {
        "user_aud": {"user_id": "users"},
        "role_aud": {"role_id": "roles"},
        "permission_aud": {"permission_id": "permissions"},
        "user_roles_aud": {"user_id": "users", "role_id": "roles"},
        "role_permissions_aud": {"role_id": "roles", "permission_id": "permissions"},
    }
    connection = op.get_bind()
    for table, columns in references.items():
        for column, parent in columns.items():
            orphan = connection.execute(
                sa.text(
                    f"SELECT 1 FROM {table} AS history LEFT JOIN {parent} AS parent "
                    f"ON history.{column} = parent.id WHERE parent.id IS NULL"
                )
            ).first()
            if orphan:
                raise RuntimeError(
                    "Cannot downgrade: historical records refer to permanently deleted entities."
                )
    for table, columns in references.items():
        with op.batch_alter_table(table, naming_convention=_NAMING) as batch:
            batch.drop_constraint(f"fk_{table}_id_entity_aud", type_="foreignkey")
            for column, parent in columns.items():
                batch.create_foreign_key(
                    f"fk_{table}_{column}_{parent}", parent, [column], ["id"], ondelete="CASCADE"
                )
    op.drop_index("ix_entity_aud_entity_type", table_name="entity_aud")
    op.drop_table("entity_aud")
