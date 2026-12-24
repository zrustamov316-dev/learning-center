"""phase 3A lesson materials and submissions

Revision ID: 002_phase3a
Revises: 001_initial
"""
from alembic import op
import sqlalchemy as sa

revision = "002_phase3a"
down_revision = "001_initial"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "lesson_materials",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("lesson_id", sa.Integer(), sa.ForeignKey("lessons.id", ondelete="CASCADE"), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("file_url", sa.String(length=2048), nullable=False),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default="0"),
    )
    op.create_table(
        "group_students",
        sa.Column("group_id", sa.Integer(), sa.ForeignKey("groups.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("student_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
    )
    op.create_table(
        "submissions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("assignment_id", sa.Integer(), sa.ForeignKey("assignments.id", ondelete="SET NULL")),
        sa.Column("group_lesson_id", sa.Integer(), sa.ForeignKey("group_lessons.id", ondelete="CASCADE"), nullable=False),
        sa.Column("student_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("file_url", sa.String(length=2048)),
        sa.Column("github_url", sa.String(length=2048)),
        sa.Column("comment", sa.Text()),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="submitted"),
        sa.Column("submitted_at", sa.DateTime(timezone=True)),
        sa.UniqueConstraint("group_lesson_id", "student_id", name="uq_submissions_group_lesson_student"),
    )


def downgrade() -> None:
    op.drop_table("submissions")
    op.drop_table("group_students")
    op.drop_table("lesson_materials")
