"""Add items and custody workflow permissions.

Revision ID: c4d7a928e106
Revises: f83b20a9d641
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "c4d7a928e106"
down_revision: str | Sequence[str] | None = "f83b20a9d641"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        for action in (
            "create:item",
            "read:item",
            "update:item",
            "delete:item",
            "submit:item",
            "verify:item",
            "approve:item",
        ):
            op.execute(f"ALTER TYPE enum_permission_action ADD VALUE IF NOT EXISTS '{action}'")

    item_status = sa.Enum(
        "draft",
        "done",
        "verified",
        "reviewed",
        name="enum_item_status",
        native_enum=False,
        create_constraint=True,
    )
    op.create_table(
        "items",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("status", item_status, server_default="draft", nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_by", sa.Uuid(), nullable=True),
        sa.Column("updated_by", sa.Uuid(), nullable=True),
        sa.Column("deleted_by", sa.Uuid(), nullable=True),
        sa.Column("version_id", sa.Integer(), server_default="1", nullable=False),
        sa.ForeignKeyConstraint(["created_by"], ["users.id"], name="fk_items_created_by"),
        sa.ForeignKeyConstraint(["updated_by"], ["users.id"], name="fk_items_updated_by"),
        sa.ForeignKeyConstraint(["deleted_by"], ["users.id"], name="fk_items_deleted_by"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_items_name", "items", ["name"], unique=False)

    op.create_table(
        "item_aud",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("version_id", sa.Uuid(), nullable=False),
        sa.Column(
            "record_timestamp",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column("item_id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=True),
        sa.Column("status", sa.String(length=16), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_by", sa.Uuid(), nullable=True),
        sa.Column("updated_by", sa.Uuid(), nullable=True),
        sa.Column("deleted_by", sa.Uuid(), nullable=True),
        sa.Column("version", sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(["id"], ["entity_aud.id"], name="fk_item_aud_id_entity_aud"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_item_aud_item_id", "item_aud", ["item_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_item_aud_item_id", table_name="item_aud")
    op.drop_table("item_aud")
    op.drop_index("ix_items_name", table_name="items")
    op.drop_table("items")
