from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.grading import compute_gpa, credits_earned
from app.models import Role, Student, User
from app.schemas import UserRegister
from app.security import hash_password


def create_student_account(db: Session, data: UserRegister, year_level: int = 1) -> Student:
    """Create a User (role=student) and its Student profile in one transaction."""
    if db.scalar(select(User.id).where(User.email == data.email)) is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Email already registered")

    user = User(
        email=data.email,
        hashed_password=hash_password(data.password),
        role=Role.student,
    )
    user.student = Student(
        first_name=data.first_name,
        last_name=data.last_name,
        date_of_birth=data.date_of_birth,
        program=data.program,
        year_level=year_level,
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:  # lost a race with a concurrent registration
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Email already registered")
    return user.student


def build_academic_record(student: Student) -> dict:
    enrollments = sorted(student.enrollments, key=lambda e: (e.semester, e.course.code))
    return {
        "student": student,
        "enrollments": enrollments,
        "gpa": compute_gpa(enrollments),
        "credits_earned": credits_earned(enrollments),
    }
