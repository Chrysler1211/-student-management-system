from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select

from app.dependencies import DbSession
from app.models import User
from app.schemas import StudentOut, Token, UserRegister
from app.security import DUMMY_HASH, create_access_token, verify_password
from app.services import create_student_account

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=StudentOut, status_code=status.HTTP_201_CREATED)
def register(payload: UserRegister, db: DbSession):
    """Self-registration. Always creates a *student*; admins are never self-created."""
    return create_student_account(db, payload)


@router.post("/login", response_model=Token)
def login(form: Annotated[OAuth2PasswordRequestForm, Depends()], db: DbSession):
    """OAuth2 password flow: send `username` (the email) and `password` as form data."""
    user = db.scalar(select(User).where(User.email == form.username.strip().lower()))
    # Always run a bcrypt check so response time doesn't reveal whether the email exists.
    valid = verify_password(form.password, user.hashed_password if user else DUMMY_HASH)
    if user is None or not valid:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            "Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not user.is_active:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Account is disabled")
    return Token(access_token=create_access_token(user.id))
