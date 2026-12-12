from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.dependencies import DbSession, require_admin
from app.models import Course, Enrollment, Student
from app.schemas import EnrollmentCreate, EnrollmentOut, EnrollmentUpdate

router = APIRouter(
    prefix="/admin/enrollments",
    tags=["admin: enrollments & grades"],
    dependencies=[Depends(require_admin)],
)


def _get_enrollment_or_404(db, enrollment_id: int) -> Enrollment:
    enrollment = db.get(Enrollment, enrollment_id)
    if enrollment is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Enrollment not found")
    return enrollment


@router.post("", response_model=EnrollmentOut, status_code=status.HTTP_201_CREATED)
def create_enrollment(payload: EnrollmentCreate, db: DbSession):
    if db.get(Student, payload.student_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Student not found")
    if db.get(Course, payload.course_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Course not found")

    enrollment = Enrollment(**payload.model_dump())
    db.add(enrollment)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Student is already enrolled in this course for that semester"
        )
    return enrollment


@router.get("", response_model=list[EnrollmentOut])
def list_enrollments(
    db: DbSession,
    student_id: int | None = None,
    course_id: int | None = None,
    semester: str | None = None,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
):
    stmt = select(Enrollment)
    if student_id is not None:
        stmt = stmt.where(Enrollment.student_id == student_id)
    if course_id is not None:
        stmt = stmt.where(Enrollment.course_id == course_id)
    if semester is not None:
        stmt = stmt.where(Enrollment.semester == semester)
    return db.scalars(stmt.order_by(Enrollment.id).offset(skip).limit(limit)).all()


@router.patch("/{enrollment_id}", response_model=EnrollmentOut)
def record_score(enrollment_id: int, payload: EnrollmentUpdate, db: DbSession):
    """Set the score (0-100), or send `{"score": null}` to clear it."""
    enrollment = _get_enrollment_or_404(db, enrollment_id)
    enrollment.score = payload.score
    db.commit()
    return enrollment


@router.delete("/{enrollment_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_enrollment(enrollment_id: int, db: DbSession):
    db.delete(_get_enrollment_or_404(db, enrollment_id))
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
