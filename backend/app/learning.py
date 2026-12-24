import os
import uuid
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from .auth import current_user
from .db import get_db
from .models import (
    Assignment,
    Group,
    GroupLesson,
    Lesson,
    LessonMaterial,
    Submission,
    User,
    group_students,
)

router = APIRouter(prefix="/api/v1")
UPLOAD_ROOT = Path(os.getenv("UPLOAD_ROOT", "uploads"))
MAX_UPLOAD_BYTES = int(os.getenv("MAX_UPLOAD_BYTES", str(10 * 1024 * 1024)))
ALLOWED_EXTENSIONS = {".pdf", ".doc", ".docx", ".zip", ".png", ".jpg", ".jpeg"}


def is_student(user: User) -> bool:
    return any(role.code == "student" for role in user.roles)


def member_group_ids(db: Session, user_id: int) -> list[int]:
    rows = db.execute(
        select(group_students.c.group_id).where(
            group_students.c.student_id == user_id,
            group_students.c.is_active.is_(True),
        )
    ).all()
    return [row.group_id for row in rows]


def ensure_member(db: Session, user: User, group_id: int):
    if group_id not in member_group_ids(db, user.id):
        raise HTTPException(status_code=403, detail="You are not a member of this group")


@router.get("/dashboard")
def dashboard(user: User = Depends(current_user), db: Session = Depends(get_db)):
    if not is_student(user):
        raise HTTPException(status_code=403, detail="Student scope required")
    ids = member_group_ids(db, user.id)
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    today = db.query(GroupLesson).filter(
        GroupLesson.group_id.in_(ids),
        GroupLesson.scheduled_at >= datetime(now.year, now.month, now.day),
        GroupLesson.scheduled_at < datetime(now.year, now.month, now.day + 1),
    ).all()
    upcoming = db.query(GroupLesson).filter(
        GroupLesson.group_id.in_(ids),
        GroupLesson.due_at >= now,
    ).order_by(GroupLesson.due_at).limit(10).all()
    return {
        "today_lessons": [
            {"id": item.id, "lesson_id": item.lesson_id, "scheduled_at": item.scheduled_at}
            for item in today
        ],
        "calendar": [{"id": item.id, "scheduled_at": item.scheduled_at} for item in today],
        "upcoming_tasks": [
            {"id": item.id, "lesson_id": item.lesson_id, "due_at": item.due_at}
            for item in upcoming
        ],
    }


@router.get("/groups")
def groups(user: User = Depends(current_user), db: Session = Depends(get_db)):
    ids = member_group_ids(db, user.id)
    rows = db.query(Group).filter(Group.id.in_(ids), Group.is_active.is_(True)).all()
    return [{"id": row.id, "name": row.name, "course_id": row.course_id} for row in rows]


@router.get("/groups/{group_id}/lessons")
def group_lessons(group_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    ensure_member(db, user, group_id)
    rows = db.query(GroupLesson).filter(GroupLesson.group_id == group_id).order_by(GroupLesson.scheduled_at).all()
    return [
        {
            "id": row.id,
            "lesson_id": row.lesson_id,
            "scheduled_at": row.scheduled_at,
            "due_at": row.due_at,
        }
        for row in rows
    ]


@router.get("/lessons/{lesson_id}")
def lesson(lesson_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    row = db.query(Lesson).filter(Lesson.id == lesson_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Lesson not found")
    enrollment = db.query(GroupLesson).join(Group, Group.id == GroupLesson.group_id).filter(
        GroupLesson.lesson_id == lesson_id,
        GroupLesson.group_id.in_(member_group_ids(db, user.id)),
    ).first()
    if not enrollment:
        raise HTTPException(status_code=403, detail="Lesson is not available")
    return {
        "id": row.id,
        "course_id": row.course_id,
        "title": row.title,
        "description": row.description,
        "sort_order": row.sort_order,
    }


@router.get("/lessons/{lesson_id}/materials")
def materials(lesson_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    lesson_row = db.query(Lesson).filter(Lesson.id == lesson_id).first()
    if not lesson_row:
        raise HTTPException(status_code=404, detail="Lesson not found")
    if not db.query(GroupLesson).filter(
        GroupLesson.lesson_id == lesson_id,
        GroupLesson.group_id.in_(member_group_ids(db, user.id)),
    ).first():
        raise HTTPException(status_code=403, detail="Lesson is not available")
    rows = db.query(LessonMaterial).filter(LessonMaterial.lesson_id == lesson_id).all()
    return [{"id": row.id, "title": row.title, "file_url": row.file_url, "sort_order": row.sort_order} for row in rows]


@router.post("/group-lessons/{group_lesson_id}/submissions")
async def submit(
    group_lesson_id: int,
    github_url: str | None = Form(default=None),
    comment: str | None = Form(default=None),
    file: UploadFile | None = File(default=None),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    gl = db.get(GroupLesson, group_lesson_id)
    if not gl or gl.group_id not in member_group_ids(db, user.id):
        raise HTTPException(status_code=403, detail="Submission is not available")
    assignment = db.query(Assignment).filter(Assignment.lesson_id == gl.lesson_id).first()
    if not assignment:
        raise HTTPException(status_code=404, detail="Assignment not found")
    if not file and not github_url:
        raise HTTPException(status_code=400, detail="File or GitHub URL is required")

    file_url = None
    if file:
        suffix = Path(file.filename or "").suffix.lower()
        if suffix not in ALLOWED_EXTENSIONS:
            raise HTTPException(status_code=400, detail="Unsupported file type")
        content = await file.read(MAX_UPLOAD_BYTES + 1)
        if len(content) > MAX_UPLOAD_BYTES:
            raise HTTPException(status_code=413, detail="File too large")
        UPLOAD_ROOT.mkdir(parents=True, exist_ok=True)
        stored_name = f"{uuid.uuid4().hex}{suffix}"
        (UPLOAD_ROOT / stored_name).write_bytes(content)
        file_url = f"/api/v1/submissions/files/{stored_name}"

    existing = db.query(Submission).filter(
        Submission.group_lesson_id == group_lesson_id,
        Submission.student_id == user.id,
    ).first()
    if existing:
        existing.file_url = file_url or existing.file_url
        existing.github_url = github_url or existing.github_url
        existing.comment = comment
        existing.status = "submitted"
        existing.submitted_at = datetime.now(timezone.utc).replace(tzinfo=None)
    else:
        existing = Submission(
            assignment_id=assignment.id,
            group_lesson_id=group_lesson_id,
            student_id=user.id,
            file_url=file_url,
            github_url=github_url,
            comment=comment,
        )
        db.add(existing)
    db.commit()
    db.refresh(existing)
    return {
        "id": existing.id,
        "group_lesson_id": existing.group_lesson_id,
        "student_id": existing.student_id,
        "file_url": existing.file_url,
        "github_url": existing.github_url,
        "comment": existing.comment,
        "status": existing.status,
    }


@router.get("/submissions/{submission_id}")
def submission(submission_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    row = db.get(Submission, submission_id)
    if not row:
        raise HTTPException(status_code=404, detail="Submission not found")
    if row.student_id != user.id:
        raise HTTPException(status_code=403, detail="Submission is private")
    return {
        "id": row.id,
        "group_lesson_id": row.group_lesson_id,
        "student_id": row.student_id,
        "file_url": row.file_url,
        "github_url": row.github_url,
        "comment": row.comment,
        "status": row.status,
    }


@router.get("/submissions/files/{filename}")
def submission_file(filename: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    row = db.query(Submission).filter(Submission.file_url == f"/api/v1/submissions/files/{filename}").first()
    if not row or row.student_id != user.id:
        raise HTTPException(status_code=403, detail="File access denied")
    path = UPLOAD_ROOT / filename
    if not path.exists():
        raise HTTPException(status_code=404, detail="File not found")
    return FileResponse(path)
