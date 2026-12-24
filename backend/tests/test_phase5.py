import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db import Base, get_db
from app.main import app
from app.models import Payment, Role, User
from app.security import create_access_token, hash_password


@pytest.fixture()
def phase5_client():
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
        student_role = Role(code="student", name="Student")
        admin_role = Role(code="admin", name="Admin")
        s1 = User(email="s1@test", full_name="Student One", password_hash=hash_password("pass"), is_active=True)
        s2 = User(email="s2@test", full_name="Student Two", password_hash=hash_password("pass"), is_active=True)
        admin = User(email="admin@test", full_name="Admin", password_hash=hash_password("pass"), is_active=True)
        s1.roles = [student_role]; s2.roles = [student_role]; admin.roles = [admin_role]
        db.add_all([student_role, admin_role, s1, s2, admin])
        db.flush()
        p1 = Payment(student_id=s1.id, amount=100000, status="paid", type="tuition", invoice_no="INV-1")
        p2 = Payment(student_id=s2.id, amount=200000, status="pending", type="tuition", invoice_no="INV-2")
        db.add_all([p1, p2]); db.commit()
        ids = (s1.id, s2.id)
    with TestClient(app) as client:
        yield client, ids
    app.dependency_overrides.clear()


def headers(user_id, role="student"):
    return {"Authorization": f"Bearer {create_access_token(user_id, [role])}"}


def test_student_cannot_read_other_payment(phase5_client):
    client, (s1, s2) = phase5_client
    response = client.get("/api/v1/payments/2", headers=headers(s1))
    assert response.status_code == 403


def test_student_cannot_read_other_receipt(phase5_client):
    client, (s1, s2) = phase5_client
    response = client.get("/api/v1/payments/2/receipt.pdf", headers=headers(s1))
    assert response.status_code == 403


def test_student_payments_list_is_scoped(phase5_client):
    client, (s1, s2) = phase5_client
    response = client.get("/api/v1/payments", headers=headers(s1))
    assert response.status_code == 200
    assert all(row["student_id"] == s1 for row in response.json())
