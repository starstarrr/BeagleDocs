"""categories for obligations, with user pins that survive re-processing

Revision ID: 0006
Revises: 0005
Create Date: 2026-12-08 10:00:00.000000

"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

NEW_TENANT_TABLES = ("categories", "category_pins")

revision: str = "0006"
down_revision: str | None = "0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "categories",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("workspace_id", sa.UUID(), nullable=False),
        sa.Column("name", sa.String(length=40), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["workspace_id"], ["workspaces.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("workspace_id", "name", name="uq_category_name"),
    )
    op.create_index(op.f("ix_categories_workspace_id"), "categories", ["workspace_id"], unique=False)
    op.create_table(
        "category_pins",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("workspace_id", sa.UUID(), nullable=False),
        sa.Column("fingerprint", sa.String(length=64), nullable=False),
        sa.Column("category_id", sa.UUID(), nullable=True),
        sa.ForeignKeyConstraint(["workspace_id"], ["workspaces.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["category_id"], ["categories.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("workspace_id", "fingerprint", name="uq_category_pin"),
    )
    op.create_index(op.f("ix_category_pins_workspace_id"), "category_pins", ["workspace_id"], unique=False)
    op.add_column("obligations", sa.Column("category_id", sa.UUID(), nullable=True))
    op.add_column("obligations", sa.Column("category_source", sa.String(length=8), nullable=True))
    op.create_index(op.f("ix_obligations_category_id"), "obligations", ["category_id"], unique=False)
    op.create_foreign_key(
        "fk_obligations_category_id_categories",
        "obligations",
        "categories",
        ["category_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.add_column(
        "workspaces", sa.Column("categories_seeded", sa.Boolean(), server_default="false", nullable=False)
    )
    for table in NEW_TENANT_TABLES:
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")
        op.execute(
            f"CREATE POLICY tenant_isolation ON {table} "
            "USING (workspace_id = NULLIF(current_setting('app.workspace_id', true), '')::uuid) "
            "WITH CHECK (workspace_id = NULLIF(current_setting('app.workspace_id', true), '')::uuid)"
        )


def downgrade() -> None:
    for table in NEW_TENANT_TABLES:
        op.execute(f"DROP POLICY IF EXISTS tenant_isolation ON {table}")
    op.drop_column("workspaces", "categories_seeded")
    op.drop_constraint("fk_obligations_category_id_categories", "obligations", type_="foreignkey")
    op.drop_index(op.f("ix_obligations_category_id"), table_name="obligations")
    op.drop_column("obligations", "category_source")
    op.drop_column("obligations", "category_id")
    op.drop_index(op.f("ix_category_pins_workspace_id"), table_name="category_pins")
    op.drop_table("category_pins")
    op.drop_index(op.f("ix_categories_workspace_id"), table_name="categories")
    op.drop_table("categories")
