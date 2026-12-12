from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.dependencies import DbSession, get_current_user, require_admin
from app.models import Course, Enrollment
from app.schemas import CourseCreate, CourseOut, CourseUpdate

router = APIRouter(prefix="/courses", tags=["courses"])


def _get_course_or_404(db, course_id: int) -> Course:
    course = db.get(Course, course_id)
    if course is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Course not found")
    return course


# Any logged-in user can read the catalogue; only admins can change it.
@router.get("", response_model=list[CourseOut], dependencies=[Depends(get_current_user)])
def list_courses(
    db: DbSession,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
):
    return db.scalars(select(Course).order_by(Course.code).offset(skip).limit(limit)).all()


@router.get("/{course_id}", response_model=CourseOut, dependencies=[Depends(get_current_user)])
def get_course(course_id: int, db: DbSession):
    return _get_course_or_404(db, course_id)


@router.post(
    "",
    response_model=CourseOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_admin)],
)
def create_course(payload: CourseCreate, db: DbSession):
    if db.scalar(select(Course.id).where(Course.code == payload.code)):
        raise HTTPException(status.HTTP_409_CONFLICT, "Course code already exists")
    course = Course(**payload.model_dump())
    db.add(course)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Course code already exists")
    return course


@router.patch("/{course_id}", response_model=CourseOut, dependencies=[Depends(require_admin)])
def update_course(course_id: int, payload: CourseUpdate, db: DbSession):
    course = _get_course_or_404(db, course_id)
    for field, value in payload.model_dump(exclude_none=True).items():
        setattr(course, field, value)
    db.commit()
    return course


@router.delete(
    "/{course_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_admin)],
)
def delete_course(course_id: int, db: DbSession):
    course = _get_course_or_404(db, course_id)
    if db.scalar(select(Enrollment.id).where(Enrollment.course_id == course_id).limit(1)):
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Cannot delete a course that has enrollments"
        )
    db.delete(course)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
