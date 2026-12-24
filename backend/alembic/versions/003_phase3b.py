"""phase 3B teacher reviews and assessments

Revision ID: 003_phase3b
Revises: 002_phase3a
"""
from alembic import op
import sqlalchemy as sa

revision = "003_phase3b"
down_revision = "002_phase3a"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "submission_reviews",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("submission_id", sa.Integer(), sa.ForeignKey("submissions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("teacher_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("comment", sa.Text()),
        sa.Column("score", sa.Integer()),
        sa.Column("status", sa.String(length=30), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP")),
    )


def downgrade() -> None:
    op.drop_table("submission_reviews")
