"""Create an administrator account:  python -m app.create_admin admin@school.edu"""
import argparse
import getpass
import sys

from sqlalchemy import select

from app.database import Base, SessionLocal, engine
from app.models import Role, User
from app.security import hash_password


def main() -> None:
    parser = argparse.ArgumentParser(description="Create an administrator account")
    parser.add_argument("email")
    args = parser.parse_args()
    email = args.email.strip().lower()

    password = getpass.getpass("Password (min 8 chars): ")
    if len(password) < 8 or len(password.encode()) > 72:
        sys.exit("Password must be 8 characters and at most 72 bytes.")
    if password != getpass.getpass("Confirm password: "):
        sys.exit("Passwords do not match.")

    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        if db.scalar(select(User.id).where(User.email == email)):
            sys.exit(f"A user with email {email} already exists.")
        db.add(User(email=email, hashed_password=hash_password(password), role=Role.admin))
        db.commit()
    print(f"Administrator {email} created.")


if __name__ == "__main__":
    main()
