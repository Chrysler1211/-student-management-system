from fastapi import APIRouter, Query
from sqlalchemy import select

from app.dependencies import CurrentStudent, DbSession
from app.models import Enrollment
from app.schemas import AcademicRecord, EnrollmentOut, StudentOut
from app.services import build_academic_record

router = APIRouter(prefix="/me", tags=["student: my records"])


@router.get("", response_model=StudentOut)
def my_profile(student: CurrentStudent):
    return student


@router.get("/enrollments", response_model=list[EnrollmentOut])
def my_enrollments(
    student: CurrentStudent,
    db: DbSession,
    semester: str | None = Query(default=None, examples=["2026-Fall"]),
):
    stmt = select(Enrollment).where(Enrollment.student_id == student.id)
    if semester:
        stmt = stmt.where(Enrollment.semester == semester)
    return db.scalars(stmt.order_by(Enrollment.semester, Enrollment.id)).all()


@router.get("/academic-record", response_model=AcademicRecord)
def my_academic_record(student: CurrentStudent):
    return build_academic_record(student)
