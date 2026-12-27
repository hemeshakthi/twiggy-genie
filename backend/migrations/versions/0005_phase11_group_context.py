"""Phase 11 group ordering & weather context schema: groups, group_participants, group_items, weather_cache.

Revision ID: 0005_phase11_group_context
Revises: 0004_phase10_memory
Create Date: 2026-12-27 12:35:00
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0005_phase11_group_context"
down_revision: Union[str, Sequence[str], None] = "0004_phase10_memory"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "profiles",
        sa.Column("suggestions_opt_out", sa.Boolean(), nullable=False, server_default=sa.text("false")),
    )

    op.create_table(
        "groups",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("owner_user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("invite_token_hash", sa.Text(), nullable=False),
        sa.Column("restaurant_id", sa.Text(), nullable=True),
        sa.Column("status", sa.Text(), nullable=False, server_default="OPEN"),
        sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("max_participants", sa.Integer(), nullable=False, server_default="12"),
        sa.Column("per_person_budget", sa.Integer(), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("active_confirmation_id", sa.Text(), nullable=True),
        sa.Column("placed_order_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.CheckConstraint(
            "status IN ('OPEN', 'PREVIEWED', 'PLACED', 'EXPIRED', 'CANCELLED')",
            name="ck_groups_status",
        ),
        sa.ForeignKeyConstraint(["owner_user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["restaurant_id"], ["restaurants.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("invite_token_hash"),
    )
    op.create_index("ix_groups_owner_user_id", "groups", ["owner_user_id"])

    op.create_table(
        "group_participants",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("group_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("token_hash", sa.Text(), nullable=True),
        sa.Column("display_name", sa.Text(), nullable=False),
        sa.Column("diet", sa.Text(), nullable=False),
        sa.Column("allergens", postgresql.ARRAY(sa.Text()), nullable=False, server_default="{}"),
        sa.Column("role", sa.Text(), nullable=False, server_default="guest"),
        sa.Column("status", sa.Text(), nullable=False, server_default="ACTIVE"),
        sa.Column("joined_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("removed_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("diet IN ('veg', 'jain', 'eggetarian', 'nonveg')", name="ck_gp_diet"),
        sa.CheckConstraint("role IN ('owner', 'guest')", name="ck_gp_role"),
        sa.CheckConstraint("status IN ('ACTIVE', 'REMOVED')", name="ck_gp_status"),
        sa.ForeignKeyConstraint(["group_id"], ["groups.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("token_hash"),
    )
    op.create_index("ix_group_participants_group_id", "group_participants", ["group_id"])

    op.create_table(
        "group_items",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("group_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("participant_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("dish_id", sa.Text(), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.CheckConstraint("quantity >= 1 AND quantity <= 50", name="ck_group_items_qty"),
        sa.ForeignKeyConstraint(["dish_id"], ["dishes.id"]),
        sa.ForeignKeyConstraint(["group_id"], ["groups.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["participant_id"], ["group_participants.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("group_id", "participant_id", "dish_id", name="uq_group_item_part_dish"),
    )
    op.create_index("ix_group_items_group_id", "group_items", ["group_id"])

    op.alter_column("confirmations", "cart_id", existing_type=postgresql.UUID(as_uuid=True), nullable=True)
    op.add_column(
        "confirmations",
        sa.Column("group_id", postgresql.UUID(as_uuid=True), nullable=True),
    )
    op.create_foreign_key(
        "fk_confirmations_group_id",
        "confirmations",
        "groups",
        ["group_id"],
        ["id"],
        ondelete="CASCADE",
    )

    op.create_table(
        "weather_cache",
        sa.Column("city", sa.Text(), nullable=False),
        sa.Column("provider", sa.Text(), nullable=False),
        sa.Column("condition", sa.Text(), nullable=False),
        sa.Column("temp_c", sa.Double(), nullable=False),
        sa.Column("is_raining", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("weather_code", sa.Integer(), nullable=True),
        sa.Column("fetched_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("city"),
    )


def downgrade() -> None:
    op.drop_table("weather_cache")
    op.drop_constraint("fk_confirmations_group_id", "confirmations", type_="foreignkey")
    op.drop_column("confirmations", "group_id")
    op.alter_column("confirmations", "cart_id", existing_type=postgresql.UUID(as_uuid=True), nullable=False)
    op.drop_index("ix_group_items_group_id", table_name="group_items")
    op.drop_table("group_items")
    op.drop_index("ix_group_participants_group_id", table_name="group_participants")
    op.drop_table("group_participants")
    op.drop_index("ix_groups_owner_user_id", table_name="groups")
    op.drop_table("groups")
    op.drop_column("profiles", "suggestions_opt_out")
