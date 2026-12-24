"""phase 4 rewards rankings shop

Revision ID: 004_phase4
Revises: 003_phase3b
"""
from alembic import op
import sqlalchemy as sa

revision = "004_phase4"
down_revision = "003_phase3b"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("groups", sa.Column("branch_id", sa.Integer()))
    op.create_table(
        "student_balances",
        sa.Column("student_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("xp", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("silver", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP")),
    )
    op.create_table(
        "xp_silver_transactions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("currency", sa.String(length=20), nullable=False),
        sa.Column("delta", sa.Integer(), nullable=False),
        sa.Column("source_type", sa.String(length=30), nullable=False),
        sa.Column("source_id", sa.Integer()),
        sa.Column("idempotency_key", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.UniqueConstraint("idempotency_key", name="uq_xp_silver_idempotency_key"),
    )
    op.create_table(
        "shop_items",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text()),
        sa.Column("category", sa.String(length=100)),
        sa.Column("price_silver", sa.Integer(), nullable=False),
        sa.Column("stock", sa.Integer()),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
    )
    op.create_table(
        "purchase_transactions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("shop_item_id", sa.Integer(), sa.ForeignKey("shop_items.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("unit_price_silver", sa.Integer(), nullable=False),
        sa.Column("total_silver", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="completed"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP")),
    )
    op.create_check_constraint("ck_student_balances_xp_nonnegative", "student_balances", "xp >= 0")
    op.create_check_constraint("ck_student_balances_silver_nonnegative", "student_balances", "silver >= 0")
    op.create_check_constraint("ck_shop_items_stock_nonnegative", "shop_items", "stock IS NULL OR stock >= 0")


def downgrade() -> None:
    op.drop_table("purchase_transactions")
    op.drop_table("shop_items")
    op.drop_table("xp_silver_transactions")
    op.drop_table("student_balances")
    op.drop_column("groups", "branch_id")
