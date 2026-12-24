from datetime import datetime, timedelta, timezone

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.auth import login_attempts
from app.db import Base, get_db
from app.main import app
from app.models import Role, User
from app.security import JWT_ALGORITHM, JWT_SECRET, hash_password


@pytest.fixture()
def session_factory():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    yield factory
    Base.metadata.drop_all(engine)


@pytest.fixture()
def client(session_factory):
    def override_db():
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_db
    login_attempts.clear()
    with TestClient(app) as test_client:
        with session_factory() as db:
            student_role = Role(code="student", name="Student")
            admin_role = Role(code="admin", name="Admin")
            student = User(
                email="student@example.test",
                full_name="Demo Student",
                password_hash=hash_password("student-pass"),
                is_active=True,
            )
            student.roles = [student_role]
            admin = User(
                email="admin@example.test",
                full_name="Demo Admin",
                password_hash=hash_password("admin-pass"),
                is_active=True,
            )
            admin.roles = [admin_role]
            db.add_all([student_role, admin_role, student, admin])
            db.commit()
        yield test_client
    app.dependency_overrides.clear()


def login(client, email="student@example.test", password="student-pass"):
    return client.post("/api/v1/auth/login", json={"email": email, "password": password})


def test_wrong_password(client):
    response = login(client, password="wrong")
    assert response.status_code == 401


def test_expired_access_token(client):
    token = jwt.encode(
        {
            "sub": "1",
            "roles": ["student"],
            "type": "access",
            "iat": datetime.now(timezone.utc) - timedelta(minutes=20),
            "exp": datetime.now(timezone.utc) - timedelta(minutes=5),
        },
        JWT_SECRET,
        algorithm=JWT_ALGORITHM,
    )
    response = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 401


def test_revoked_refresh_token(client):
    login_response = login(client)
    assert login_response.status_code == 200
    refresh_token = login_response.json()["refresh_token"]
    logout_response = client.post("/api/v1/auth/logout", json={"refresh_token": refresh_token})
    assert logout_response.status_code == 204
    response = client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_token})
    assert response.status_code == 401


def test_role_guard(client):
    login_response = login(client)
    access_token = login_response.json()["access_token"]
    response = client.get(
        "/api/v1/admin-only",
        headers={"Authorization": f"Bearer {access_token}"},
    )
    assert response.status_code == 403


def test_password_change_and_login(client):
    login_response = login(client)
    access_token = login_response.json()["access_token"]
    response = client.post(
        "/api/v1/password/change",
        headers={"Authorization": f"Bearer {access_token}"},
        json={"current_password": "student-pass", "new_password": "new-student-pass"},
    )
    assert response.status_code == 200
    assert login(client, password="new-student-pass").status_code == 200


def test_login_rate_limit(client):
    for _ in range(5):
        response = login(client, password="wrong")
        assert response.status_code == 401
    response = login(client, password="wrong")
    assert response.status_code == 429
