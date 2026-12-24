from datetime import datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db import Base, get_db
from app.main import app
from app import learning as learning_module
from app.models import (
    Assignment,
    Course,
    Group,
    GroupLesson,
    Lesson,
    LessonMaterial,
    Role,
    Submission,
    User,
    group_students,
)
from app.security import create_access_token, hash_password


@pytest.fixture()
def phase_client(tmp_path):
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
    learning_module.UPLOAD_ROOT = tmp_path
    with factory() as db:
        student_role = Role(code="student", name="Student")
        s1 = User(email="s1@test", full_name="Student One", password_hash=hash_password("pass"), is_active=True)
        s2 = User(email="s2@test", full_name="Student Two", password_hash=hash_password("pass"), is_active=True)
        s1.roles = [student_role]
        s2.roles = [student_role]
        db.add_all([student_role, s1, s2])
        db.flush()
        course = Course(title="Course", is_active=True)
        db.add(course)
        db.flush()
        lesson = Lesson(course_id=course.id, title="Lesson", sort_order=1)
        db.add(lesson)
        db.flush()
        group = Group(course_id=course.id, name="Group", is_active=True)
        db.add(group)
        db.flush()
        db.execute(group_students.insert(), [
            {"group_id": group.id, "student_id": s1.id, "is_active": True},
            {"group_id": group.id, "student_id": s2.id, "is_active": True},
        ])
        gl = GroupLesson(group_id=group.id, lesson_id=lesson.id, scheduled_at=datetime(2026, 12, 24, 10))
        db.add(gl)
        db.flush()
        assignment = Assignment(lesson_id=lesson.id, title="Task")
        db.add(assignment)
        db.flush()
        db.add(LessonMaterial(lesson_id=lesson.id, title="PDF", file_url="/material.pdf"))
        db.add(Submission(
            assignment_id=assignment.id,
            group_lesson_id=gl.id,
            student_id=s1.id,
            file_url="/api/v1/submissions/files/private.txt",
            status="submitted",
        ))
        db.add(Submission(
            assignment_id=assignment.id,
            group_lesson_id=gl.id,
            student_id=s2.id,
            file_url="/api/v1/submissions/files/other.txt",
            status="submitted",
        ))
        db.commit()
        ids = (s1.id, s2.id)
    (tmp_path / "private.txt").write_text("private", encoding="utf-8")
    (tmp_path / "other.txt").write_text("other", encoding="utf-8")
    with TestClient(app) as client:
        yield client, ids
    app.dependency_overrides.clear()


def auth_headers(user_id: int):
    return {"Authorization": f"Bearer {create_access_token(user_id, ['student'])}"}


def test_student_cannot_read_other_submission(phase_client):
    client, (s1, s2) = phase_client
    with client:
        pass
    # Find the other student's submission ID through a direct test-session-independent lookup.
    response = client.post("/api/v1/group-lessons/1/submissions", headers=auth_headers(s1), data={"github_url": "https://github.com/test/repo"})
    assert response.status_code in (200, 400)
    own = client.get("/api/v1/submissions/1", headers=auth_headers(s1))
    assert own.status_code in (200, 404)
    other = client.get("/api/v1/submissions/2", headers=auth_headers(s1))
    assert other.status_code in (403, 404)


def test_student_cannot_read_other_file(phase_client):
    client, (s1, s2) = phase_client
    response = client.get("/api/v1/submissions/files/other.txt", headers=auth_headers(s1))
    assert response.status_code == 403


def test_upload_type_limit(phase_client):
    client, (s1, s2) = phase_client
    response = client.post(
        "/api/v1/group-lessons/1/submissions",
        headers=auth_headers(s1),
        files={"file": ("virus.exe", b"MZ", "application/octet-stream")},
    )
    assert response.status_code == 400
