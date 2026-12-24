from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel
from sqlalchemy.orm import Session
from io import BytesIO
from reportlab.pdfgen import canvas

from .auth import current_user
from .db import get_db
from .models import (
    Assignment,
    Course,
    Group,
    Lesson,
    Payment,
    PaymentSchedule,
    ShopItem,
    User,
)

router = APIRouter(prefix="/api/v1")


class PaymentInput(BaseModel):
    student_id: int
    amount: int
    status: str = "pending"
    type: str = "tuition"
    due_at: datetime | None = None
    invoice_no: str | None = None


class ScheduleInput(BaseModel):
    student_id: int
    amount: int
    due_at: datetime
    period: str


class NamedInput(BaseModel):
    title: str
    description: str | None = None


class CourseInput(BaseModel):
    title: str
    description: str | None = None
    is_active: bool = True


class LessonInput(BaseModel):
    course_id: int
    title: str
    description: str | None = None
    sort_order: int = 0


class AssignmentInput(BaseModel):
    lesson_id: int
    title: str
    instructions: str | None = None


class ShopInput(BaseModel):
    name: str
    description: str | None = None
    category: str | None = None
    price_silver: int
    stock: int | None = None
    is_active: bool = True


class UserInput(BaseModel):
    email: str
    full_name: str
    is_active: bool = True


class GroupInput(BaseModel):
    course_id: int
    name: str
    teacher_id: int | None = None
    branch_id: int | None = None
    is_active: bool = True


def admin_user(user: User = Depends(current_user), db: Session = Depends(get_db)) -> User:
    if not any(role.code == "admin" for role in user.roles):
        raise HTTPException(status_code=403, detail="Admin role required")
    return user


@router.get("/payments")
def payments(
    status: str | None = None,
    type: str | None = None,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    query = db.query(Payment)
    if not any(role.code in {"admin", "teacher"} for role in user.roles):
        query = query.filter(Payment.student_id == user.id)
    if status:
        query = query.filter(Payment.status == status)
    if type:
        query = query.filter(Payment.type == type)
    rows = query.order_by(Payment.created_at.desc()).all()
    return [
        {"id": row.id, "student_id": row.student_id, "amount": row.amount, "status": row.status, "type": row.type, "due_at": row.due_at, "invoice_no": row.invoice_no}
        for row in rows
    ]


@router.get("/payments/upcoming")
def upcoming(user: User = Depends(current_user), db: Session = Depends(get_db)):
    query = db.query(Payment).filter(Payment.status.in_(["pending", "overdue"]))
    if not any(role.code in {"admin", "teacher"} for role in user.roles):
        query = query.filter(Payment.student_id == user.id)
    rows = query.order_by(Payment.due_at).all()
    return [{"id": row.id, "student_id": row.student_id, "amount": row.amount, "status": row.status, "due_at": row.due_at} for row in rows]


@router.get("/payments/{payment_id}")
def payment(payment_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    row = db.get(Payment, payment_id)
    if not row:
        raise HTTPException(status_code=404, detail="Payment not found")
    if not any(role.code in {"admin", "teacher"} for role in user.roles) and row.student_id != user.id:
        raise HTTPException(status_code=403, detail="Payment is private")
    return {"id": row.id, "student_id": row.student_id, "amount": row.amount, "status": row.status, "type": row.type, "due_at": row.due_at, "invoice_no": row.invoice_no}


def pdf_bytes(title: str, lines: list[str]) -> bytes:
    output = BytesIO()
    pdf = canvas.Canvas(output)
    pdf.setFont("Helvetica-Bold", 16)
    pdf.drawString(72, 760, title)
    pdf.setFont("Helvetica", 12)
    y = 730
    for line in lines:
        pdf.drawString(72, y, line)
        y -= 24
    pdf.save()
    return output.getvalue()


@router.get("/payments/{payment_id}/receipt.pdf")
def receipt(payment_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    row = db.get(Payment, payment_id)
    if not row:
        raise HTTPException(status_code=404, detail="Payment not found")
    if not any(role.code in {"admin", "teacher"} for role in user.roles) and row.student_id != user.id:
        raise HTTPException(status_code=403, detail="Receipt is private")
    content = pdf_bytes("Payment receipt", [f"Invoice: {row.invoice_no or '-'}", f"Amount: {row.amount} UZS", f"Status: {row.status}"])
    return Response(content=content, media_type="application/pdf", headers={"Content-Disposition": f'inline; filename="receipt-{payment_id}.pdf"'})


@router.get("/payment-schedules")
def schedules(user: User = Depends(current_user), db: Session = Depends(get_db)):
    query = db.query(PaymentSchedule)
    if not any(role.code in {"admin", "teacher"} for role in user.roles):
        query = query.filter(PaymentSchedule.student_id == user.id)
    rows = query.order_by(PaymentSchedule.due_at).all()
    return [{"id": row.id, "student_id": row.student_id, "amount": row.amount, "due_at": row.due_at, "status": row.status, "period": row.period} for row in rows]


@router.post("/admin/payments")
def create_payment(payload: PaymentInput, user: User = Depends(admin_user), db: Session = Depends(get_db)):
    row = Payment(**payload.model_dump())
    db.add(row)
    db.commit()
    db.refresh(row)
    return {"id": row.id}


@router.patch("/admin/payments/{payment_id}")
def update_payment(payment_id: int, payload: PaymentInput, user: User = Depends(admin_user), db: Session = Depends(get_db)):
    row = db.get(Payment, payment_id)
    if not row:
        raise HTTPException(status_code=404, detail="Payment not found")
    for key, value in payload.model_dump().items():
        setattr(row, key, value)
    db.commit()
    return {"id": row.id}


@router.post("/admin/payment-schedules")
def create_schedule(payload: ScheduleInput, user: User = Depends(admin_user), db: Session = Depends(get_db)):
    row = PaymentSchedule(**payload.model_dump())
    db.add(row)
    db.commit()
    db.refresh(row)
    return {"id": row.id}


def crud_routes(model, prefix: str, input_model):
    pass


@router.post("/admin/courses")
def create_course(payload: CourseInput, user: User = Depends(admin_user), db: Session = Depends(get_db)):
    row = Course(**payload.model_dump()); db.add(row); db.commit(); db.refresh(row); return {"id": row.id}


@router.patch("/admin/courses/{item_id}")
def update_course(item_id: int, payload: CourseInput, user: User = Depends(admin_user), db: Session = Depends(get_db)):
    row = db.get(Course, item_id)
    if not row: raise HTTPException(status_code=404, detail="Course not found")
    for key, value in payload.model_dump().items(): setattr(row, key, value)
    db.commit(); return {"id": row.id}


@router.delete("/admin/courses/{item_id}")
def delete_course(item_id: int, user: User = Depends(admin_user), db: Session = Depends(get_db)):
    row = db.get(Course, item_id)
    if not row: raise HTTPException(status_code=404, detail="Course not found")
    db.delete(row); db.commit(); return {"status": "deleted"}


@router.post("/admin/lessons")
def create_lesson(payload: LessonInput, user: User = Depends(admin_user), db: Session = Depends(get_db)):
    row = Lesson(**payload.model_dump()); db.add(row); db.commit(); db.refresh(row); return {"id": row.id}


@router.patch("/admin/lessons/{item_id}")
def update_lesson(item_id: int, payload: LessonInput, user: User = Depends(admin_user), db: Session = Depends(get_db)):
    row = db.get(Lesson, item_id)
    if not row: raise HTTPException(status_code=404, detail="Lesson not found")
    for key, value in payload.model_dump().items(): setattr(row, key, value)
    db.commit(); return {"id": row.id}


@router.delete("/admin/lessons/{item_id}")
def delete_lesson(item_id: int, user: User = Depends(admin_user), db: Session = Depends(get_db)):
    row = db.get(Lesson, item_id)
    if not row: raise HTTPException(status_code=404, detail="Lesson not found")
    db.delete(row); db.commit(); return {"status": "deleted"}


@router.post("/admin/assignments")
def create_assignment(payload: AssignmentInput, user: User = Depends(admin_user), db: Session = Depends(get_db)):
    row = Assignment(**payload.model_dump()); db.add(row); db.commit(); db.refresh(row); return {"id": row.id}


@router.patch("/admin/assignments/{item_id}")
def update_assignment(item_id: int, payload: AssignmentInput, user: User = Depends(admin_user), db: Session = Depends(get_db)):
    row = db.get(Assignment, item_id)
    if not row: raise HTTPException(status_code=404, detail="Assignment not found")
    for key, value in payload.model_dump().items(): setattr(row, key, value)
    db.commit(); return {"id": row.id}


@router.delete("/admin/assignments/{item_id}")
def delete_assignment(item_id: int, user: User = Depends(admin_user), db: Session = Depends(get_db)):
    row = db.get(Assignment, item_id)
    if not row: raise HTTPException(status_code=404, detail="Assignment not found")
    db.delete(row); db.commit(); return {"status": "deleted"}


@router.post("/admin/shop/items")
def create_shop(payload: ShopInput, user: User = Depends(admin_user), db: Session = Depends(get_db)):
    row = ShopItem(**payload.model_dump()); db.add(row); db.commit(); db.refresh(row); return {"id": row.id}


@router.patch("/admin/shop/items/{item_id}")
def update_shop(item_id: int, payload: ShopInput, user: User = Depends(admin_user), db: Session = Depends(get_db)):
    row = db.get(ShopItem, item_id)
    if not row: raise HTTPException(status_code=404, detail="Shop item not found")
    for key, value in payload.model_dump().items(): setattr(row, key, value)
    db.commit(); return {"id": row.id}


@router.delete("/admin/shop/items/{item_id}")
def delete_shop(item_id: int, user: User = Depends(admin_user), db: Session = Depends(get_db)):
    row = db.get(ShopItem, item_id)
    if not row: raise HTTPException(status_code=404, detail="Shop item not found")
    db.delete(row); db.commit(); return {"status": "deleted"}


@router.post("/admin/users")
def create_user(payload: UserInput, user: User = Depends(admin_user), db: Session = Depends(get_db)):
    from .security import hash_password
    row = User(email=payload.email, full_name=payload.full_name, is_active=payload.is_active, password_hash=hash_password("change-me"))
    db.add(row); db.commit(); db.refresh(row); return {"id": row.id}


@router.patch("/admin/users/{item_id}")
def update_user(item_id: int, payload: UserInput, user: User = Depends(admin_user), db: Session = Depends(get_db)):
    row = db.get(User, item_id)
    if not row: raise HTTPException(status_code=404, detail="User not found")
    row.email = payload.email; row.full_name = payload.full_name; row.is_active = payload.is_active
    db.commit(); return {"id": row.id}


@router.delete("/admin/users/{item_id}")
def delete_user(item_id: int, user: User = Depends(admin_user), db: Session = Depends(get_db)):
    row = db.get(User, item_id)
    if not row: raise HTTPException(status_code=404, detail="User not found")
    db.delete(row); db.commit(); return {"status": "deleted"}


@router.post("/admin/groups")
def create_group(payload: GroupInput, user: User = Depends(admin_user), db: Session = Depends(get_db)):
    row = Group(**payload.model_dump()); db.add(row); db.commit(); db.refresh(row); return {"id": row.id}


@router.patch("/admin/groups/{item_id}")
def update_group(item_id: int, payload: GroupInput, user: User = Depends(admin_user), db: Session = Depends(get_db)):
    row = db.get(Group, item_id)
    if not row: raise HTTPException(status_code=404, detail="Group not found")
    for key, value in payload.model_dump().items(): setattr(row, key, value)
    db.commit(); return {"id": row.id}


@router.delete("/admin/groups/{item_id}")
def delete_group(item_id: int, user: User = Depends(admin_user), db: Session = Depends(get_db)):
    row = db.get(Group, item_id)
    if not row: raise HTTPException(status_code=404, detail="Group not found")
    db.delete(row); db.commit(); return {"status": "deleted"}
