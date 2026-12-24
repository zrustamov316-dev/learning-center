from datetime import datetime

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, String, Table, Text, UniqueConstraint
from sqlalchemy.orm import relationship

from .db import Base


user_roles = Table(
    "user_roles",
    Base.metadata,
    Column("user_id", Integer, ForeignKey("users.id"), primary_key=True),
    Column("role_id", Integer, ForeignKey("roles.id"), primary_key=True),
)


class Role(Base):
    __tablename__ = "roles"

    id = Column(Integer, primary_key=True)
    code = Column(String(50), unique=True, nullable=False)
    name = Column(String(255), nullable=False)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    email = Column(String(255), unique=True, nullable=False)
    full_name = Column(String(255), nullable=False)
    password_hash = Column(String(255), nullable=False)
    is_active = Column(Boolean, nullable=False, default=True)
    preferred_language = Column(String(10), nullable=False, default="uz")
    theme = Column(String(20), nullable=False, default="light")
    notifications_enabled = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)

    roles = relationship("Role", secondary=user_roles, lazy="joined")


class RefreshToken(Base):
    __tablename__ = "refresh_tokens"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    token_hash = Column(String(255), nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    revoked_at = Column(DateTime(timezone=True))
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    replaced_by_token_id = Column(Integer)
    device_info = Column(Text)


class Course(Base):
    __tablename__ = "courses"
    id = Column(Integer, primary_key=True)
    title = Column(String(255), nullable=False)
    description = Column(Text)
    is_active = Column(Boolean, nullable=False, default=True)


class Lesson(Base):
    __tablename__ = "lessons"
    id = Column(Integer, primary_key=True)
    course_id = Column(Integer, ForeignKey("courses.id"), nullable=False)
    title = Column(String(255), nullable=False)
    description = Column(Text)
    sort_order = Column(Integer, nullable=False, default=0)


class LessonMaterial(Base):
    __tablename__ = "lesson_materials"
    id = Column(Integer, primary_key=True)
    lesson_id = Column(Integer, ForeignKey("lessons.id"), nullable=False)
    title = Column(String(255), nullable=False)
    file_url = Column(String(2048), nullable=False)
    sort_order = Column(Integer, nullable=False, default=0)


class Group(Base):
    __tablename__ = "groups"
    id = Column(Integer, primary_key=True)
    course_id = Column(Integer, ForeignKey("courses.id"), nullable=False)
    name = Column(String(255), nullable=False)
    teacher_id = Column(Integer, ForeignKey("users.id"))
    branch_id = Column(Integer, nullable=True)
    is_active = Column(Boolean, nullable=False, default=True)


group_students = Table(
    "group_students",
    Base.metadata,
    Column("group_id", Integer, ForeignKey("groups.id"), primary_key=True),
    Column("student_id", Integer, ForeignKey("users.id"), primary_key=True),
    Column("is_active", Boolean, nullable=False, default=True),
)


class GroupLesson(Base):
    __tablename__ = "group_lessons"
    id = Column(Integer, primary_key=True)
    group_id = Column(Integer, ForeignKey("groups.id"), nullable=False)
    lesson_id = Column(Integer, ForeignKey("lessons.id"), nullable=False)
    scheduled_at = Column(DateTime(timezone=True), nullable=False)
    due_at = Column(DateTime(timezone=True))


class Assignment(Base):
    __tablename__ = "assignments"
    id = Column(Integer, primary_key=True)
    lesson_id = Column(Integer, ForeignKey("lessons.id"), nullable=False, unique=True)
    title = Column(String(255), nullable=False)
    instructions = Column(Text)
    allowed_submission_types = Column(String(255))


class Submission(Base):
    __tablename__ = "submissions"
    __table_args__ = (UniqueConstraint("group_lesson_id", "student_id", name="uq_submissions_group_lesson_student"),)

    id = Column(Integer, primary_key=True)
    assignment_id = Column(Integer, ForeignKey("assignments.id"))
    group_lesson_id = Column(Integer, ForeignKey("group_lessons.id"), nullable=False)
    student_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    file_url = Column(String(2048))
    github_url = Column(String(2048))
    comment = Column(Text)
    status = Column(String(30), nullable=False, default="submitted")
    submitted_at = Column(DateTime(timezone=True), default=datetime.utcnow)


class SubmissionReview(Base):
    __tablename__ = "submission_reviews"

    id = Column(Integer, primary_key=True)
    submission_id = Column(Integer, ForeignKey("submissions.id"), nullable=False)
    teacher_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    comment = Column(Text)
    score = Column(Integer)
    status = Column(String(30), nullable=False)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)


class Attendance(Base):
    __tablename__ = "attendance"
    __table_args__ = (UniqueConstraint("group_lesson_id", "student_id", name="uq_attendance_group_lesson_student"),)

    id = Column(Integer, primary_key=True)
    group_lesson_id = Column(Integer, ForeignKey("group_lessons.id"), nullable=False)
    student_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    status = Column(String(20), nullable=False)
    marked_by = Column(Integer, ForeignKey("users.id"))
    marked_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    comment = Column(Text)


class Exam(Base):
    __tablename__ = "exams"

    id = Column(Integer, primary_key=True)
    group_id = Column(Integer, ForeignKey("groups.id"), nullable=False)
    title = Column(String(255), nullable=False)
    exam_type = Column(String(50), nullable=False)
    starts_at = Column(DateTime(timezone=True))
    ends_at = Column(DateTime(timezone=True))
    max_score = Column(Integer, nullable=False)


class ExamResult(Base):
    __tablename__ = "exam_results"
    __table_args__ = (UniqueConstraint("exam_id", "student_id", name="uq_exam_results_exam_student"),)

    id = Column(Integer, primary_key=True)
    exam_id = Column(Integer, ForeignKey("exams.id"), nullable=False)
    student_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    score = Column(Integer, nullable=False)
    graded_by = Column(Integer, ForeignKey("users.id"))
    graded_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    comment = Column(Text)


class StudentBalance(Base):
    __tablename__ = "student_balances"
    student_id = Column(Integer, ForeignKey("users.id"), primary_key=True)
    xp = Column(Integer, nullable=False, default=0)
    silver = Column(Integer, nullable=False, default=0)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow)


class RewardTransaction(Base):
    __tablename__ = "xp_silver_transactions"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    currency = Column(String(20), nullable=False)
    delta = Column(Integer, nullable=False)
    source_type = Column(String(30), nullable=False)
    source_id = Column(Integer)
    idempotency_key = Column(String(255), nullable=False, unique=True)
    description = Column(Text)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)


class Level(Base):
    __tablename__ = "levels"
    id = Column(Integer, primary_key=True)
    code = Column(String(50), nullable=False, unique=True)
    name = Column(String(255), nullable=False)
    min_xp = Column(Integer, nullable=False)
    max_xp = Column(Integer)
    sort_order = Column(Integer, nullable=False)


class ShopItem(Base):
    __tablename__ = "shop_items"
    id = Column(Integer, primary_key=True)
    name = Column(String(255), nullable=False)
    description = Column(Text)
    category = Column(String(100))
    price_silver = Column(Integer, nullable=False)
    stock = Column(Integer)
    is_active = Column(Boolean, nullable=False, default=True)


class PurchaseTransaction(Base):
    __tablename__ = "purchase_transactions"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    shop_item_id = Column(Integer, ForeignKey("shop_items.id"), nullable=False)
    quantity = Column(Integer, nullable=False)
    unit_price_silver = Column(Integer, nullable=False)
    total_silver = Column(Integer, nullable=False)
    status = Column(String(30), nullable=False, default="completed")
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)


class Payment(Base):
    __tablename__ = "payments"

    id = Column(Integer, primary_key=True)
    student_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    amount = Column(Integer, nullable=False)
    status = Column(String(30), nullable=False, default="pending")
    type = Column(String(50), nullable=False)
    due_at = Column(DateTime(timezone=True))
    paid_at = Column(DateTime(timezone=True))
    invoice_no = Column(String(100), unique=True)
    receipt_url = Column(String(2048))
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)


class PaymentSchedule(Base):
    __tablename__ = "payment_schedules"

    id = Column(Integer, primary_key=True)
    student_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    amount = Column(Integer, nullable=False)
    due_at = Column(DateTime(timezone=True), nullable=False)
    status = Column(String(30), nullable=False, default="scheduled")
    period = Column(String(50), nullable=False)
    generated_payment_id = Column(Integer, ForeignKey("payments.id"))
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)


class ExtraCourse(Base):
    __tablename__ = "extra_courses"
    id = Column(Integer, primary_key=True)
    title = Column(String(255), nullable=False)
    description = Column(Text)
    is_active = Column(Boolean, nullable=False, default=True)


class ExtraLesson(Base):
    __tablename__ = "extra_lessons"
    id = Column(Integer, primary_key=True)
    extra_course_id = Column(Integer, ForeignKey("extra_courses.id"), nullable=False)
    title = Column(String(255), nullable=False)
    video_url = Column(String(2048))
    sort_order = Column(Integer, nullable=False, default=0)


class ExtraLessonProgress(Base):
    __tablename__ = "extra_lesson_progress"
    id = Column(Integer, primary_key=True)
    extra_lesson_id = Column(Integer, ForeignKey("extra_lessons.id"), nullable=False)
    student_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    is_viewed = Column(Boolean, nullable=False, default=False)
    viewed_at = Column(DateTime(timezone=True))


class Notification(Base):
    __tablename__ = "notifications"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    type = Column(String(50), nullable=False)
    title = Column(String(255), nullable=False)
    body = Column(Text)
    data_json = Column(Text)
    is_read = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)


class NotificationJob(Base):
    __tablename__ = "notification_jobs"
    id = Column(Integer, primary_key=True)
    type = Column(String(50), nullable=False)
    payload_json = Column(Text)
    scheduled_at = Column(DateTime(timezone=True), nullable=False)
    status = Column(String(30), nullable=False, default="pending")
    attempts = Column(Integer, nullable=False, default=0)
    last_error = Column(Text)


class TelegramAccount(Base):
    __tablename__ = "telegram_accounts"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    telegram_chat_id = Column(String(100), nullable=False, unique=True)
    username = Column(String(255))
    is_connected = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
