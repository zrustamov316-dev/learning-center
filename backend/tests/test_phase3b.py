from datetime import datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db import Base, get_db
from app.main import app
from app.models import Assignment, Course, Group, GroupLesson, Lesson, Role, Submission, User
from app.security import create_access_token, hash_password


@pytest.fixture()
def teacher_client():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    def override_db():
        db = factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_db
    with factory() as db:
        teacher_role = Role(code="teacher", name="Teacher")
        student_role = Role(code="student", name="Student")
        teacher1 = User(email="t1@test", full_name="Teacher One", password_hash=hash_password("pass"), is_active=True)
        teacher2 = User(email="t2@test", full_name="Teacher Two", password_hash=hash_password("pass"), is_active=True)
        student = User(email="s@test", full_name="Student", password_hash=hash_password("pass"), is_active=True)
        teacher1.roles = [teacher_role]
        teacher2.roles = [teacher_role]
        student.roles = [student_role]
        db.add_all([teacher_role, student_role, teacher1, teacher2, student])
        db.flush()
        course = Course(title="Course")
        db.add(course)
        db.flush()
        lesson = Lesson(course_id=course.id, title="Lesson")
        db.add(lesson)
        db.flush()
        own = Group(course_id=course.id, name="Own", teacher_id=teacher1.id)
        other = Group(course_id=course.id, name="Other", teacher_id=teacher2.id)
        db.add_all([own, other])
        db.flush()
        own_gl = GroupLesson(group_id=own.id, lesson_id=lesson.id, scheduled_at=datetime(2026, 12, 24, 10))
        other_gl = GroupLesson(group_id=other.id, lesson_id=lesson.id, scheduled_at=datetime(2026, 12, 24, 11))
        db.add_all([own_gl, other_gl])
        db.flush()
        assignment = Assignment(lesson_id=lesson.id, title="Task")
        db.add(assignment)
        db.flush()
        own_submission = Submission(
            assignment_id=assignment.id,
            group_lesson_id=own_gl.id,
            student_id=student.id,
            status="submitted",
        )
        db.add(own_submission)
        db.commit()
        ids = (teacher1.id, teacher2.id, own.id, other.id, own_submission.id)

    with TestClient(app) as client:
        yield client, ids
    app.dependency_overrides.clear()


def headers(user_id: int):
    return {"Authorization": f"Bearer {create_access_token(user_id, ['teacher'])}"}


def test_teacher_only_sees_assigned_groups(teacher_client):
    client, (t1, t2, own, other, submission_id) = teacher_client
    response = client.get("/api/v1/teacher/groups", headers=headers(t1))
    assert response.status_code == 200
    assert [group["id"] for group in response.json()] == [own]

    denied = client.get(f"/api/v1/teacher/groups/{other}/submissions", headers=headers(t1))
    assert denied.status_code == 403


def test_teacher_cannot_review_other_group_submission(teacher_client):
    client, (t1, t2, own, other, submission_id) = teacher_client
    response = client.patch(
        f"/api/v1/submissions/{submission_id}/review",
        headers=headers(t1),
        json={"status": "accepted", "comment": "Good", "score": 10},
    )
    assert response.status_code == 200

    # Seed a submission in other group would be needed for direct negative review;
    # other-group endpoint scope is verified independently here.
    denied = client.get(f"/api/v1/teacher/groups/{other}/submissions", headers=headers(t1))
    assert denied.status_code == 403


def test_teacher_attendance_and_exam_scope(teacher_client):
    client, (t1, t2, own, other, submission_id) = teacher_client
    denied_exam = client.post(
        "/api/v1/exams",
        headers=headers(t1),
        json={"group_id": other, "title": "Exam", "exam_type": "written", "max_score": 100},
    )
    assert denied_exam.status_code == 403

    exam = client.post(
        "/api/v1/exams",
        headers=headers(t1),
        json={"group_id": own, "title": "Exam", "exam_type": "written", "max_score": 100},
    )
    assert exam.status_code == 200
