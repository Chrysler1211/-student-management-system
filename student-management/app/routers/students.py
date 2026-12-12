from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import or_, select
from sqlalchemy.orm import contains_eager

from app.dependencies import DbSession, require_admin
from app.models import Student, User
from app.schemas import AcademicRecord, StudentCreate, StudentOut, StudentUpdate
from app.services import build_academic_record, create_student_account

router = APIRouter(
    prefix="/admin/students",
    tags=["admin: students"],
    dependencies=[Depends(require_admin)],
)

# Columns that cannot be NULL: an explicit `null` in a PATCH body is ignored for these.
NON_NULLABLE = {"first_name", "last_name", "year_level", "is_active"}


def _get_student_or_404(db, student_id: int) -> Student:
    student = db.get(Student, student_id)
    if student is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Student not found")
    return student


@router.post("", response_model=StudentOut, status_code=status.HTTP_201_CREATED)
def create_student(payload: StudentCreate, db: DbSession):
    return create_student_account(db, payload, year_level=payload.year_level)


@router.get("", response_model=list[StudentOut])
def list_students(
    db: DbSession,
    search: str | None = Query(default=None, description="Matches name or email"),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
):
    stmt = select(Student).join(Student.user).options(contains_eager(Student.user))
    if search:
        like = f"%{search.strip()}%"
        stmt = stmt.where(
            or_(
                Student.first_name.ilike(like),
                Student.last_name.ilike(like),
                User.email.ilike(like),
            )
        )
    return db.scalars(stmt.order_by(Student.id).offset(skip).limit(limit)).all()


@router.get("/{student_id}", response_model=StudentOut)
def get_student(student_id: int, db: DbSession):
    return _get_student_or_404(db, student_id)


@router.patch("/{student_id}", response_model=StudentOut)
def update_student(student_id: int, payload: StudentUpdate, db: DbSession):
    student = _get_student_or_404(db, student_id)
    changes = {
        k: v
        for k, v in payload.model_dump(exclude_unset=True).items()
        if v is not None or k not in NON_NULLABLE
    }
    is_active = changes.pop("is_active", None)
    for field, value in changes.items():
        setattr(student, field, value)
    if is_active is not None:
        student.user.is_active = is_active
    db.commit()
    return student


@router.delete("/{student_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_student(student_id: int, db: DbSession):
    """Deletes the login account, the profile, and all of the student's enrollments."""
    student = _get_student_or_404(db, student_id)
    db.delete(student.user)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{student_id}/academic-record", response_model=AcademicRecord)
def get_student_academic_record(student_id: int, db: DbSession):
    return build_academic_record(_get_student_or_404(db, student_id))
