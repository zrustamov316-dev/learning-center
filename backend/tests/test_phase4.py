import os
import threading

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db import Base, get_db
from app.main import app
from app.models import PurchaseTransaction, Role, ShopItem, StudentBalance, User
from app.progress import PurchaseInput, RewardInput, purchase, reward_student
from app.security import create_access_token, hash_password


@pytest.fixture()
def phase4_client():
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
        teacher_role = Role(code="teacher", name="Teacher")
        student = User(email="student@test", full_name="Student", password_hash=hash_password("pass"), is_active=True)
        teacher = User(email="teacher@test", full_name="Teacher", password_hash=hash_password("pass"), is_active=True)
        student.roles = [student_role]
        teacher.roles = [teacher_role]
        db.add_all([student_role, teacher_role, student, teacher])
        db.flush()
        db.add(StudentBalance(student_id=student.id, xp=0, silver=100))
        db.add(ShopItem(name="Item", price_silver=60, stock=1, is_active=True))
        db.commit()
        ids = (student.id, teacher.id)
    with TestClient(app) as client:
        yield client, factory, ids
    app.dependency_overrides.clear()


def headers(user_id, role):
    return {"Authorization": f"Bearer {create_access_token(user_id, [role])}"}


def test_reward_is_idempotent(phase4_client):
    client, factory, (student_id, teacher_id) = phase4_client
    payload = RewardInput(source_type="attendance", source_id=10, xp=5, silver=3)
    with factory() as db:
        teacher = db.query(User).filter(User.email == "teacher@test").first()
        first = reward_student(student_id, payload, teacher, db)
        second = reward_student(student_id, payload, teacher, db)
    assert first["status"] == "applied"
    assert second["status"] == "already_applied"
    with factory() as db:
        balance = db.get(StudentBalance, student_id)
        assert (balance.xp, balance.silver) == (5, 103)


def test_purchase_prevents_negative_balances_and_stock(phase4_client):
    client, factory, (student_id, teacher_id) = phase4_client
    with factory() as db:
        student = db.query(User).filter(User.email == "student@test").first()
        item = db.query(ShopItem).first()
        result = purchase(item.id, PurchaseInput(quantity=1), student, db)
        assert result["status"] == "completed"
        balance = db.get(StudentBalance, student_id)
        assert balance.silver == 40
        assert item.stock == 0
        db.commit()
    with factory() as db:
        student = db.query(User).filter(User.email == "student@test").first()
        item = db.query(ShopItem).first()
        with pytest.raises(HTTPException) as exc:
            purchase(item.id, PurchaseInput(quantity=1), student, db)
        assert exc.value.status_code == 409


@pytest.mark.skipif(
    not os.getenv("POSTGRES_TEST_DATABASE_URL"),
    reason="POSTGRES_TEST_DATABASE_URL not configured",
)
def test_postgresql_parallel_purchase_locks():
    url = os.environ["POSTGRES_TEST_DATABASE_URL"]
    engine = create_engine(url)
    factory = sessionmaker(bind=engine)

    Base.metadata.create_all(engine)
    with factory() as db:
        db.execute(PurchaseTransaction.__table__.delete())
        db.execute(ShopItem.__table__.delete())
        db.execute(StudentBalance.__table__.delete())
        db.execute(User.__table__.delete())
        role = Role(code="student", name="Student")
        db.add(role)
        db.flush()
        user = User(email="pg-parallel@test", full_name="Parallel", password_hash="x", is_active=True)
        user.roles = [role]
        db.add(user)
        db.flush()
        db.add(StudentBalance(student_id=user.id, xp=0, silver=100))
        db.add(ShopItem(id=1, name="One", price_silver=50, stock=1, is_active=True))
        db.commit()
        user_id = user.id

    barrier = threading.Barrier(3)
    results = []

    def buy():
        barrier.wait()
        with factory() as db:
            try:
                user = db.get(User, user_id)
                purchase(1, PurchaseInput(quantity=1), user, db)
                results.append("ok")
            except Exception as exc:
                results.append(type(exc).__name__)

    threads = [threading.Thread(target=buy) for _ in range(2)]
    for thread in threads:
        thread.start()
    barrier.wait()
    for thread in threads:
        thread.join()

    assert results.count("ok") == 1
