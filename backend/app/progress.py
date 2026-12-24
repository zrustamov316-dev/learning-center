from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from .auth import current_user
from .db import get_db
from .models import (
    Group,
    Level,
    PurchaseTransaction,
    RewardTransaction,
    ShopItem,
    StudentBalance,
    User,
    group_students,
)

router = APIRouter(prefix="/api/v1")


class RewardInput(BaseModel):
    source_type: str
    source_id: int
    xp: int = 0
    silver: int = 0


class PurchaseInput(BaseModel):
    quantity: int = 1


def student_user(user: User) -> User:
    if not any(role.code == "student" for role in user.roles):
        raise HTTPException(status_code=403, detail="Student role required")
    return user


@router.get("/progress/balance")
def balance(user: User = Depends(current_user), db: Session = Depends(get_db)):
    student_user(user)
    row = db.get(StudentBalance, user.id)
    if not row:
        return {"xp": 0, "silver": 0}
    return {"xp": row.xp, "silver": row.silver}


@router.get("/progress/transactions")
def transactions(user: User = Depends(current_user), db: Session = Depends(get_db)):
    student_user(user)
    rows = db.query(RewardTransaction).filter(RewardTransaction.user_id == user.id).order_by(RewardTransaction.created_at.desc()).all()
    return [
        {"id": row.id, "currency": row.currency, "delta": row.delta, "source_type": row.source_type, "source_id": row.source_id, "created_at": row.created_at}
        for row in rows
    ]


@router.get("/levels")
def levels(db: Session = Depends(get_db)):
    rows = db.query(Level).order_by(Level.sort_order).all()
    return [{"id": row.id, "code": row.code, "name": row.name, "min_xp": row.min_xp, "max_xp": row.max_xp} for row in rows]


@router.post("/progress/rewards")
def reward(payload: RewardInput, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if not any(role.code in {"teacher", "admin"} for role in user.roles):
        raise HTTPException(status_code=403, detail="Reward permission required")
    if payload.source_type not in {"attendance", "homework", "exam"}:
        raise HTTPException(status_code=400, detail="Invalid reward source")
    if payload.xp < 0 or payload.silver < 0:
        raise HTTPException(status_code=400, detail="Rewards cannot be negative")

    # Admin/teacher caller supplies target through source-specific key only.
    raise HTTPException(status_code=501, detail="Target student is required; use source-specific reward endpoint")


@router.post("/progress/rewards/{student_id}")
def reward_student(student_id: int, payload: RewardInput, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if not any(role.code in {"teacher", "admin"} for role in user.roles):
        raise HTTPException(status_code=403, detail="Reward permission required")
    if payload.source_type not in {"attendance", "homework", "exam"}:
        raise HTTPException(status_code=400, detail="Invalid reward source")
    if payload.xp < 0 or payload.silver < 0:
        raise HTTPException(status_code=400, detail="Rewards cannot be negative")
    key = f"{payload.source_type}:{payload.source_id}:{student_id}"
    existing = db.query(RewardTransaction).filter(RewardTransaction.idempotency_key.like(key + "%")).all()
    if existing:
        return {"status": "already_applied", "transactions": len(existing)}

    balance = db.get(StudentBalance, student_id)
    if not balance:
        balance = StudentBalance(student_id=student_id, xp=0, silver=0)
        db.add(balance)
        db.flush()
    if payload.xp:
        db.add(RewardTransaction(user_id=student_id, currency="xp", delta=payload.xp, source_type=payload.source_type, source_id=payload.source_id, idempotency_key=f"{key}:xp"))
        balance.xp += payload.xp
    if payload.silver:
        db.add(RewardTransaction(user_id=student_id, currency="silver", delta=payload.silver, source_type=payload.source_type, source_id=payload.source_id, idempotency_key=f"{key}:silver"))
        balance.silver += payload.silver
    db.commit()
    return {"status": "applied"}


@router.get("/rankings")
def rankings(scope: str = "all", scope_id: int | None = None, period: str = "weekly", user: User = Depends(current_user), db: Session = Depends(get_db)):
    if period not in {"weekly", "monthly", "quarterly"}:
        raise HTTPException(status_code=400, detail="Invalid period")
    if scope not in {"group", "branch", "all"}:
        raise HTTPException(status_code=400, detail="Invalid scope")
    days = {"weekly": 7, "monthly": 31, "quarterly": 92}[period]
    since = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=days)
    query = db.query(RewardTransaction).filter(RewardTransaction.currency == "xp", RewardTransaction.created_at >= since)
    rows = query.all()
    totals: dict[int, int] = {}
    for row in rows:
        totals[row.user_id] = totals.get(row.user_id, 0) + row.delta
    if scope == "group" and scope_id:
        member_ids = [r.student_id for r in db.execute(select(group_students.c.student_id).where(group_students.c.group_id == scope_id)).all()]
        totals = {uid: value for uid, value in totals.items() if uid in member_ids}
    if scope == "branch" and scope_id:
        group_ids = [row.id for row in db.query(Group).filter(Group.branch_id == scope_id).all()]
        member_ids = {r.student_id for r in db.execute(select(group_students.c.student_id).where(group_students.c.group_id.in_(group_ids))).all()} if group_ids else set()
        totals = {uid: value for uid, value in totals.items() if uid in member_ids}
    ordered = sorted(totals.items(), key=lambda item: (-item[1], item[0]))
    return [{"rank": index, "student_id": student_id, "xp": xp} for index, (student_id, xp) in enumerate(ordered, 1)]


@router.get("/rankings/me")
def ranking_me(scope: str = "all", period: str = "weekly", user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = rankings(scope=scope, period=period, user=user, db=db)
    for row in rows:
        if row["student_id"] == user.id:
            return row
    raise HTTPException(status_code=404, detail="Student not ranked")


@router.get("/shop/items")
def shop_items(db: Session = Depends(get_db)):
    rows = db.query(ShopItem).filter(ShopItem.is_active.is_(True)).all()
    return [{"id": row.id, "name": row.name, "category": row.category, "price_silver": row.price_silver, "stock": row.stock} for row in rows]


@router.post("/shop/items/{item_id}/purchase")
def purchase(item_id: int, payload: PurchaseInput, user: User = Depends(current_user), db: Session = Depends(get_db)):
    student_user(user)
    if payload.quantity < 1:
        raise HTTPException(status_code=400, detail="Quantity must be positive")
    dialect = db.get_bind().dialect.name
    if dialect == "postgresql":
        item = db.query(ShopItem).filter(ShopItem.id == item_id).with_for_update().first()
        balance = db.query(StudentBalance).filter(StudentBalance.student_id == user.id).with_for_update().first()
    else:
        item = db.get(ShopItem, item_id)
        balance = db.get(StudentBalance, user.id)
    if not item or not item.is_active:
        raise HTTPException(status_code=404, detail="Shop item not found")
    if item.stock is not None and item.stock < payload.quantity:
        raise HTTPException(status_code=409, detail="Insufficient stock")
    if not balance:
        balance = StudentBalance(student_id=user.id, xp=0, silver=0)
        db.add(balance)
        db.flush()
    total = item.price_silver * payload.quantity
    if balance.silver < total:
        raise HTTPException(status_code=409, detail="Insufficient balance")
    balance.silver -= total
    if item.stock is not None:
        item.stock -= payload.quantity
    db.add(PurchaseTransaction(
        user_id=user.id,
        shop_item_id=item.id,
        quantity=payload.quantity,
        unit_price_silver=item.price_silver,
        total_silver=total,
    ))
    db.commit()
    return {"status": "completed", "total_silver": total}


@router.get("/shop/purchases")
def purchases(user: User = Depends(current_user), db: Session = Depends(get_db)):
    student_user(user)
    rows = db.query(PurchaseTransaction).filter(PurchaseTransaction.user_id == user.id).order_by(PurchaseTransaction.created_at.desc()).all()
    return [{"id": row.id, "shop_item_id": row.shop_item_id, "quantity": row.quantity, "total_silver": row.total_silver, "status": row.status} for row in rows]
