"""Phase 10 preference memory schema: preference_memories and profiles.memory_cleared_at.

Revision ID: 0004_phase10_memory
Revises: 0003_phase7_chat
Create Date: 2026-12-27 00:55:00
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0004_phase10_memory"
down_revision: Union[str, Sequence[str], None] = "0003_phase7_chat"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "profiles",
        sa.Column("memory_cleared_at", sa.DateTime(timezone=True), nullable=True),
    )

    op.create_table(
        "preference_memories",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("memory_key", sa.Text(), nullable=False),
        sa.Column("kind", sa.Text(), nullable=False, server_default="usual_order"),
        sa.Column("restaurant_id", sa.Text(), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("items_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="[]"),
        sa.Column("source_order_ids", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="[]"),
        sa.Column("excluded_order_ids", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="[]"),
        sa.Column("sample_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.ForeignKeyConstraint(["restaurant_id"], ["restaurants.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "memory_key", name="uq_preference_memories_user_key"),
    )
    op.create_index("ix_preference_memories_user_id", "preference_memories", ["user_id"])


def downgrade() -> None:
    op.drop_index("ix_preference_memories_user_id", table_name="preference_memories")
    op.drop_table("preference_memories")
    op.drop_column("profiles", "memory_cleared_at")
