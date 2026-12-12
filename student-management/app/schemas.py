from datetime import date

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.models import Role

SEMESTER_PATTERN = r"^\d{4}-(Spring|Summer|Fall|Winter)$"


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# ---------- auth / users ----------
class UserRegister(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    date_of_birth: date | None = None
    program: str | None = Field(default=None, max_length=100)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, v: str) -> str:
        return v.lower()

    @field_validator("password")
    @classmethod
    def bcrypt_byte_limit(cls, v: str) -> str:
        if len(v.encode("utf-8")) > 72:  # bcrypt only uses the first 72 bytes
            raise ValueError("password must be at most 72 bytes")
        return v


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserOut(ORMModel):
    id: int
    email: str
    role: Role
    is_active: bool


# ---------- students ----------
class StudentCreate(UserRegister):
    """Admin-created student: same as registration plus year level."""

    year_level: int = Field(default=1, ge=1, le=10)


class StudentUpdate(BaseModel):
    first_name: str | None = Field(default=None, min_length=1, max_length=100)
    last_name: str | None = Field(default=None, min_length=1, max_length=100)
    date_of_birth: date | None = None
    program: str | None = Field(default=None, max_length=100)
    year_level: int | None = Field(default=None, ge=1, le=10)
    is_active: bool | None = None


class StudentOut(ORMModel):
    id: int
    student_number: str
    first_name: str
    last_name: str
    date_of_birth: date | None
    program: str | None
    year_level: int
    enrollment_year: int
    user: UserOut


# ---------- courses ----------
class CourseBase(BaseModel):
    code: str = Field(min_length=2, max_length=20)
    title: str = Field(min_length=1, max_length=200)
    credits: int = Field(default=3, ge=1, le=12)

    @field_validator("code")
    @classmethod
    def normalize_code(cls, v: str) -> str:
        return v.strip().upper()


class CourseCreate(CourseBase):
    pass


class CourseUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    credits: int | None = Field(default=None, ge=1, le=12)


class CourseOut(ORMModel):
    id: int
    code: str
    title: str
    credits: int


# ---------- enrollments / academic record ----------
class EnrollmentCreate(BaseModel):
    student_id: int
    course_id: int
    semester: str = Field(pattern=SEMESTER_PATTERN, examples=["2026-Fall"])
    score: float | None = Field(default=None, ge=0, le=100)


class EnrollmentUpdate(BaseModel):
    score: float | None = Field(default=None, ge=0, le=100)


class EnrollmentOut(ORMModel):
    id: int
    student_id: int
    semester: str
    score: float | None
    letter_grade: str | None
    grade_points: float | None
    course: CourseOut


class AcademicRecord(ORMModel):
    student: StudentOut
    enrollments: list[EnrollmentOut]
    gpa: float | None
    credits_earned: int
