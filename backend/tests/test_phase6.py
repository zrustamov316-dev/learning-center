import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db import Base, get_db
from app.main import app
from app.models import ExtraCourse, Notification, Role, User
from app.security import create_access_token


@pytest.fixture()
def phase6_client():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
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
        role = Role(code="student", name="Student")
        user = User(email="student@test", full_name="Student", password_hash="x", is_active=True)
        user.roles = [role]
        db.add_all([role, user])
        db.flush()
        db.add(ExtraCourse(title="Extra", is_active=True))
        db.add(Notification(user_id=user.id, type="test", title="Notice", body="Body"))
        db.commit()
        user_id = user.id
    with TestClient(app) as client:
        yield client, user_id
    app.dependency_overrides.clear()


def test_extra_courses_empty_or_available(phase6_client):
    client, _ = phase6_client
    response = client.get("/api/v1/extra-courses")
    assert response.status_code == 200
    assert response.json()


def test_telegram_webhook_requires_secret(monkeypatch, phase6_client):
    client, _ = phase6_client
    monkeypatch.setenv("TELEGRAM_WEBHOOK_SECRET", "secret")
    response = client.post(
        "/api/v1/telegram/webhook",
        headers={"X-Telegram-Bot-Api-Secret-Token": "wrong"},
        json={},
    )
    assert response.status_code == 401


def test_settings_get_and_update(phase6_client):
    client, user_id = phase6_client
    headers = {"Authorization": f"Bearer {create_access_token(user_id, ['student'])}"}
    response = client.get("/api/v1/settings", headers=headers)
    assert response.status_code == 200
    response = client.put(
        "/api/v1/settings",
        headers=headers,
        json={"preferred_language": "ru", "theme": "dark", "notifications_enabled": False},
    )
    assert response.status_code == 200
    assert response.json()["preferred_language"] == "ru"
