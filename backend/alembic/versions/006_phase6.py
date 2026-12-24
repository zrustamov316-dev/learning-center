"""phase 6 extra courses notifications telegram

Revision ID: 006_phase6
Revises: 005_phase5
"""
from alembic import op
import sqlalchemy as sa

revision = "006_phase6"
down_revision = "005_phase5"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("users", sa.Column("preferred_language", sa.String(length=10), nullable=False, server_default="uz"))
    op.add_column("users", sa.Column("theme", sa.String(length=20), nullable=False, server_default="light"))
    op.add_column("users", sa.Column("notifications_enabled", sa.Boolean(), nullable=False, server_default=sa.text("true")))
    op.create_table(
        "extra_courses",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text()),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
    )
    op.create_table(
        "extra_lessons",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("extra_course_id", sa.Integer(), sa.ForeignKey("extra_courses.id", ondelete="CASCADE"), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("video_url", sa.String(length=2048)),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default="0"),
    )
    op.create_table(
        "extra_lesson_progress",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("extra_lesson_id", sa.Integer(), sa.ForeignKey("extra_lessons.id", ondelete="CASCADE"), nullable=False),
        sa.Column("student_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("is_viewed", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("viewed_at", sa.DateTime(timezone=True)),
    )
    op.create_table(
        "notifications",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("type", sa.String(length=50), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("body", sa.Text()),
        sa.Column("data_json", sa.Text()),
        sa.Column("is_read", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP")),
    )
    op.create_table(
        "notification_jobs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("type", sa.String(length=50), nullable=False),
        sa.Column("payload_json", sa.Text()),
        sa.Column("scheduled_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="pending"),
        sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("last_error", sa.Text()),
    )
    op.create_table(
        "telegram_accounts",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("telegram_chat_id", sa.String(length=100), nullable=False, unique=True),
        sa.Column("username", sa.String(length=255)),
        sa.Column("is_connected", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP")),
    )


def downgrade() -> None:
    op.drop_table("telegram_accounts")
    op.drop_table("notification_jobs")
    op.drop_table("notifications")
    op.drop_table("extra_lesson_progress")
    op.drop_table("extra_lessons")
    op.drop_table("extra_courses")
    op.drop_column("users", "notifications_enabled")
    op.drop_column("users", "theme")
    op.drop_column("users", "preferred_language")
