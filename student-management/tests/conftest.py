import os

# Force a throwaway config *before* the app is imported, so tests can never touch a real DB.
os.environ["DATABASE_URL"] = "sqlite://"
os.environ["BCRYPT_ROUNDS"] = "4"
os.environ["SECRET_KEY"] = "test-secret-key-that-is-at-least-32-bytes-long"

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.models import Role, User
from app.security import hash_password

ADMIN_EMAIL = "admin@example.com"
ADMIN_PASSWORD = "AdminPass123"


@pytest.fixture()
def session_factory():
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    yield sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture()
def client(session_factory):
    def override_get_db():
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app)  # not used as a context manager: skips the startup create_all
    app.dependency_overrides.clear()


@pytest.fixture()
def login(client):
    def _login(email: str, password: str) -> dict:
        resp = client.post("/auth/login", data={"username": email, "password": password})
        assert resp.status_code == 200, resp.text
        return {"Authorization": f"Bearer {resp.json()['access_token']}"}

    return _login


@pytest.fixture()
def student_payload():
    return {
        "email": "alice@example.com",
        "password": "Sup3rSecret!",
        "first_name": "Alice",
        "last_name": "Nguyen",
        "program": "Computer Science",
    }


@pytest.fixture()
def admin_headers(session_factory, login):
    with session_factory() as db:
        db.add(
            User(
                email=ADMIN_EMAIL,
                hashed_password=hash_password(ADMIN_PASSWORD),
                role=Role.admin,
            )
        )
        db.commit()
    return login(ADMIN_EMAIL, ADMIN_PASSWORD)


@pytest.fixture()
def registered_student(client, student_payload):
    resp = client.post("/auth/register", json=student_payload)
    assert resp.status_code == 201, resp.text
    return resp.json()


@pytest.fixture()
def student_headers(registered_student, student_payload, login):
    return login(student_payload["email"], student_payload["password"])
