import os
from datetime import datetime, timedelta
from urllib.request import Request, urlopen
from urllib.parse import quote

from .db import SessionLocal
from .models import (
    GroupLesson,
    Payment,
    Submission,
    SubmissionReview,
    TelegramAccount,
    group_students,
)


def send_telegram(chat_id: str, text: str) -> None:
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    if not token:
        raise RuntimeError("TELEGRAM_BOT_TOKEN is not configured")
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = f"chat_id={quote(chat_id)}&text={quote(text)}".encode()
    request = Request(url, data=payload, headers={"Content-Type": "application/x-www-form-urlencoded"})
    with urlopen(request, timeout=10):
        return


def run_notification_jobs() -> dict[str, int]:
    counts = {"task_reminders": 0, "grades": 0, "payments": 0}
    db = SessionLocal()
    try:
        now = datetime.utcnow()
        task_window = now + timedelta(hours=3)
        for gl in db.query(GroupLesson).filter(
            GroupLesson.due_at >= now,
            GroupLesson.due_at <= task_window,
        ).all():
            student_ids = [
                row.student_id
                for row in db.execute(
                    group_students.select().where(
                        group_students.c.group_id == gl.group_id,
                        group_students.c.is_active.is_(True),
                    )
                ).all()
            ]
            for student_id in student_ids:
                account = db.query(TelegramAccount).filter(TelegramAccount.user_id == student_id).first()
                if account:
                    send_telegram(account.telegram_chat_id, "Vazifaga 3 soatdan kam vaqt qoldi.")
            counts["task_reminders"] += 1
        for review in db.query(SubmissionReview).filter(SubmissionReview.created_at >= now - timedelta(minutes=5)).all():
            submission = db.get(Submission, review.submission_id)
            account = db.query(TelegramAccount).filter(TelegramAccount.user_id == submission.student_id).first() if submission else None
            if account:
                send_telegram(account.telegram_chat_id, "Yangi vazifa bahosi mavjud.")
            counts["grades"] += 1
        for payment in db.query(Payment).filter(Payment.status.in_(["pending", "overdue"])).all():
            account = db.query(TelegramAccount).filter(TelegramAccount.user_id == payment.student_id).first()
            if account:
                send_telegram(account.telegram_chat_id, "To'lov eslatmasi: muddati yaqin yoki to'lov bajarilmagan.")
            counts["payments"] += 1
        return counts
    finally:
        db.close()
