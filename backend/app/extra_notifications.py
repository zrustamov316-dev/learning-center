import os
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel
from sqlalchemy.orm import Session

from .auth import current_user
from .db import get_db
from .models import ExtraCourse, ExtraLesson, ExtraLessonProgress, Notification, TelegramAccount, User

router = APIRouter(prefix="/api/v1")


class TelegramConnectInput(BaseModel):
    telegram_chat_id: str
    username: str | None = None


class SettingsInput(BaseModel):
    preferred_language: str = "uz"
    theme: str = "light"
    notifications_enabled: bool = True


@router.get("/settings")
def get_settings(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return {
        "preferred_language": user.preferred_language,
        "theme": user.theme,
        "notifications_enabled": user.notifications_enabled,
    }


@router.put("/settings")
def update_settings(payload: SettingsInput, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if payload.preferred_language not in {"uz", "ru", "en"}:
        raise HTTPException(status_code=400, detail="Unsupported language")
    if payload.theme not in {"light", "dark"}:
        raise HTTPException(status_code=400, detail="Unsupported theme")
    user.preferred_language = payload.preferred_language
    user.theme = payload.theme
    user.notifications_enabled = payload.notifications_enabled
    db.commit()
    return payload.model_dump()


@router.get("/extra-courses")
def extra_courses(db: Session = Depends(get_db)):
    rows = db.query(ExtraCourse).filter(ExtraCourse.is_active.is_(True)).all()
    return [{"id": row.id, "title": row.title, "description": row.description} for row in rows]


@router.get("/extra-courses/{course_id}")
def extra_course(course_id: int, db: Session = Depends(get_db)):
    row = db.get(ExtraCourse, course_id)
    if not row:
        raise HTTPException(status_code=404, detail="Extra course not found")
    lessons = db.query(ExtraLesson).filter(ExtraLesson.extra_course_id == course_id).order_by(ExtraLesson.sort_order).all()
    return {"id": row.id, "title": row.title, "description": row.description, "lessons": [{"id": lesson.id, "title": lesson.title, "video_url": lesson.video_url} for lesson in lessons]}


@router.post("/extra-lessons/{lesson_id}/view")
def mark_extra_viewed(lesson_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    row = db.query(ExtraLessonProgress).filter(
        ExtraLessonProgress.extra_lesson_id == lesson_id,
        ExtraLessonProgress.student_id == user.id,
    ).first()
    if not row:
        row = ExtraLessonProgress(extra_lesson_id=lesson_id, student_id=user.id)
        db.add(row)
    row.is_viewed = True
    row.viewed_at = datetime.utcnow()
    db.commit()
    return {"status": "ok"}


@router.get("/notifications")
def notifications(user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.query(Notification).filter(Notification.user_id == user.id).order_by(Notification.created_at.desc()).all()
    return [{"id": row.id, "type": row.type, "title": row.title, "body": row.body, "is_read": row.is_read} for row in rows]


@router.patch("/notifications/{notification_id}/read")
def read_notification(notification_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    row = db.get(Notification, notification_id)
    if not row or row.user_id != user.id:
        raise HTTPException(status_code=404, detail="Notification not found")
    row.is_read = True
    db.commit()
    return {"status": "ok"}


@router.post("/notifications/read-all")
def read_all_notifications(user: User = Depends(current_user), db: Session = Depends(get_db)):
    db.query(Notification).filter(Notification.user_id == user.id).update({"is_read": True})
    db.commit()
    return {"status": "ok"}


@router.post("/telegram/connect")
def telegram_connect(payload: TelegramConnectInput, user: User = Depends(current_user), db: Session = Depends(get_db)):
    row = db.query(TelegramAccount).filter(TelegramAccount.user_id == user.id).first()
    if not row:
        row = TelegramAccount(user_id=user.id)
        db.add(row)
    row.telegram_chat_id = payload.telegram_chat_id
    row.username = payload.username
    row.is_connected = True
    db.commit()
    return {"status": "connected"}


@router.post("/telegram/webhook")
async def telegram_webhook(request: Request):
    expected = os.getenv("TELEGRAM_WEBHOOK_SECRET")
    if not expected or request.headers.get("X-Telegram-Bot-Api-Secret-Token") != expected:
        raise HTTPException(status_code=401, detail="Invalid Telegram webhook secret")
    await request.json()
    return {"status": "ok"}
