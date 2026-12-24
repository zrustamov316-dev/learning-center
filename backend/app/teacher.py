from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from .auth import current_user
from .db import get_db
from .models import (
    Attendance,
    Exam,
    ExamResult,
    Group,
    GroupLesson,
    Submission,
    SubmissionReview,
    User,
)

router = APIRouter(prefix="/api/v1")


class ReviewInput(BaseModel):
    status: str
    comment: str | None = None
    score: int | None = None


class AttendanceInput(BaseModel):
    student_id: int
    status: str
    comment: str | None = None


class ExamInput(BaseModel):
    group_id: int
    title: str
    exam_type: str
    starts_at: datetime | None = None
    ends_at: datetime | None = None
    max_score: int


class ExamResultInput(BaseModel):
    student_id: int
    score: int
    comment: str | None = None


def require_teacher(user: User = Depends(current_user)) -> User:
    if not any(role.code == "teacher" for role in user.roles):
        raise HTTPException(status_code=403, detail="Teacher role required")
    return user


def own_group(db: Session, teacher_id: int, group_id: int) -> Group:
    group = db.get(Group, group_id)
    if not group or group.teacher_id != teacher_id:
        raise HTTPException(status_code=403, detail="Group is not assigned to this teacher")
    return group


def submission_in_teacher_group(db: Session, teacher_id: int, submission_id: int) -> Submission:
    submission = db.get(Submission, submission_id)
    if not submission:
        raise HTTPException(status_code=404, detail="Submission not found")
    gl = db.get(GroupLesson, submission.group_lesson_id)
    own_group(db, teacher_id, gl.group_id)
    return submission


@router.get("/teacher/groups")
def teacher_groups(user: User = Depends(require_teacher), db: Session = Depends(get_db)):
    groups = db.query(Group).filter(Group.teacher_id == user.id, Group.is_active.is_(True)).all()
    return [{"id": group.id, "name": group.name, "course_id": group.course_id} for group in groups]


@router.get("/teacher/groups/{group_id}/submissions")
def group_submissions(group_id: int, user: User = Depends(require_teacher), db: Session = Depends(get_db)):
    own_group(db, user.id, group_id)
    rows = (
        db.query(Submission)
        .join(GroupLesson, GroupLesson.id == Submission.group_lesson_id)
        .filter(GroupLesson.group_id == group_id)
        .all()
    )
    return [
        {
            "id": row.id,
            "student_id": row.student_id,
            "group_lesson_id": row.group_lesson_id,
            "status": row.status,
            "file_url": row.file_url,
            "github_url": row.github_url,
        }
        for row in rows
    ]


@router.patch("/submissions/{submission_id}/review")
def review_submission(
    submission_id: int,
    payload: ReviewInput,
    user: User = Depends(require_teacher),
    db: Session = Depends(get_db),
):
    submission = submission_in_teacher_group(db, user.id, submission_id)
    submission.status = payload.status
    submission.comment = payload.comment
    db.add(SubmissionReview(
        submission_id=submission.id,
        teacher_id=user.id,
        comment=payload.comment,
        score=payload.score,
        status=payload.status,
    ))
    db.commit()
    db.refresh(submission)
    return {"id": submission.id, "status": submission.status, "comment": submission.comment}


@router.get("/attendance/group-lessons/{group_lesson_id}")
def attendance_list(group_lesson_id: int, user: User = Depends(require_teacher), db: Session = Depends(get_db)):
    gl = db.get(GroupLesson, group_lesson_id)
    if not gl:
        raise HTTPException(status_code=404, detail="Group lesson not found")
    own_group(db, user.id, gl.group_id)
    rows = db.query(Attendance).filter(Attendance.group_lesson_id == group_lesson_id).all()
    return [{"id": row.id, "student_id": row.student_id, "status": row.status, "comment": row.comment} for row in rows]


@router.post("/attendance/group-lessons/{group_lesson_id}")
@router.patch("/attendance/group-lessons/{group_lesson_id}")
def attendance_save(
    group_lesson_id: int,
    payload: AttendanceInput,
    user: User = Depends(require_teacher),
    db: Session = Depends(get_db),
):
    gl = db.get(GroupLesson, group_lesson_id)
    if not gl:
        raise HTTPException(status_code=404, detail="Group lesson not found")
    own_group(db, user.id, gl.group_id)
    row = db.query(Attendance).filter(
        Attendance.group_lesson_id == group_lesson_id,
        Attendance.student_id == payload.student_id,
    ).first()
    if not row:
        row = Attendance(group_lesson_id=group_lesson_id, student_id=payload.student_id)
        db.add(row)
    row.status = payload.status
    row.comment = payload.comment
    row.marked_by = user.id
    row.marked_at = datetime.now(timezone.utc).replace(tzinfo=None)
    db.commit()
    db.refresh(row)
    return {"id": row.id, "student_id": row.student_id, "status": row.status}


@router.post("/exams")
def create_exam(payload: ExamInput, user: User = Depends(require_teacher), db: Session = Depends(get_db)):
    own_group(db, user.id, payload.group_id)
    exam = Exam(**payload.model_dump())
    db.add(exam)
    db.commit()
    db.refresh(exam)
    return {"id": exam.id, "group_id": exam.group_id, "title": exam.title}


@router.get("/exams")
def list_exams(user: User = Depends(require_teacher), db: Session = Depends(get_db)):
    group_ids = [g.id for g in db.query(Group).filter(Group.teacher_id == user.id).all()]
    return [
        {"id": exam.id, "group_id": exam.group_id, "title": exam.title, "max_score": exam.max_score}
        for exam in db.query(Exam).filter(Exam.group_id.in_(group_ids)).all()
    ]


@router.patch("/exams/{exam_id}")
def update_exam(exam_id: int, payload: ExamInput, user: User = Depends(require_teacher), db: Session = Depends(get_db)):
    exam = db.get(Exam, exam_id)
    if not exam:
        raise HTTPException(status_code=404, detail="Exam not found")
    own_group(db, user.id, exam.group_id)
    for key, value in payload.model_dump(exclude={"group_id"}).items():
        setattr(exam, key, value)
    db.commit()
    db.refresh(exam)
    return {"id": exam.id, "title": exam.title}


@router.get("/exams/{exam_id}/results")
def exam_results(exam_id: int, user: User = Depends(require_teacher), db: Session = Depends(get_db)):
    exam = db.get(Exam, exam_id)
    if not exam:
        raise HTTPException(status_code=404, detail="Exam not found")
    own_group(db, user.id, exam.group_id)
    rows = db.query(ExamResult).filter(ExamResult.exam_id == exam_id).all()
    return [{"id": row.id, "student_id": row.student_id, "score": row.score, "comment": row.comment} for row in rows]


@router.post("/exams/{exam_id}/results")
def save_exam_result(exam_id: int, payload: ExamResultInput, user: User = Depends(require_teacher), db: Session = Depends(get_db)):
    exam = db.get(Exam, exam_id)
    if not exam:
        raise HTTPException(status_code=404, detail="Exam not found")
    own_group(db, user.id, exam.group_id)
    row = db.query(ExamResult).filter(ExamResult.exam_id == exam_id, ExamResult.student_id == payload.student_id).first()
    if not row:
        row = ExamResult(exam_id=exam_id, student_id=payload.student_id)
        db.add(row)
    row.score = payload.score
    row.comment = payload.comment
    row.graded_by = user.id
    db.commit()
    db.refresh(row)
    return {"id": row.id, "student_id": row.student_id, "score": row.score}
