from datetime import timedelta

from app.security import create_access_token


def test_register_creates_student(client, student_payload):
    resp = client.post("/auth/register", json=student_payload)
    assert resp.status_code == 201
    body = resp.json()
    assert body["first_name"] == "Alice"
    assert body["user"]["email"] == "alice@example.com"
    assert body["user"]["role"] == "student"
    assert body["student_number"].endswith(f"-{body['id']:06d}")
    assert "password" not in resp.text and "hashed_password" not in resp.text


def test_register_cannot_choose_admin_role(client, student_payload):
    resp = client.post("/auth/register", json={**student_payload, "role": "admin"})
    assert resp.status_code == 201
    assert resp.json()["user"]["role"] == "student"


def test_register_duplicate_email_is_case_insensitive(client, student_payload, registered_student):
    resp = client.post(
        "/auth/register", json={**student_payload, "email": "ALICE@Example.com"}
    )
    assert resp.status_code == 409


def test_register_validation(client, student_payload):
    assert client.post("/auth/register", json={**student_payload, "password": "short"}).status_code == 422
    assert client.post("/auth/register", json={**student_payload, "email": "nope"}).status_code == 422
    too_long = {**student_payload, "password": "é" * 40}  # 80 bytes > bcrypt's 72
    assert client.post("/auth/register", json=too_long).status_code == 422


def test_login_success(client, student_payload, registered_student):
    resp = client.post(
        "/auth/login",
        data={"username": student_payload["email"], "password": student_payload["password"]},
    )
    assert resp.status_code == 200
    assert resp.json()["token_type"] == "bearer"
    assert resp.json()["access_token"]


def test_login_wrong_password_and_unknown_user(client, student_payload, registered_student):
    wrong = client.post("/auth/login", data={"username": student_payload["email"], "password": "bad-password"})
    unknown = client.post("/auth/login", data={"username": "ghost@example.com", "password": "whatever123"})
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()  # no user enumeration


def test_protected_route_requires_token(client):
    assert client.get("/me").status_code == 401


def test_invalid_token_rejected(client):
    resp = client.get("/me", headers={"Authorization": "Bearer not.a.jwt"})
    assert resp.status_code == 401


def test_expired_token_rejected(client, registered_student):
    token = create_access_token(registered_student["user"]["id"], timedelta(minutes=-1))
    resp = client.get("/me", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 401


def test_token_for_deleted_user_rejected(client):
    token = create_access_token(9999)
    assert client.get("/me", headers={"Authorization": f"Bearer {token}"}).status_code == 401


def test_deactivated_account_cannot_login_or_use_old_token(
    client, admin_headers, student_payload, registered_student, student_headers
):
    resp = client.patch(
        f"/admin/students/{registered_student['id']}",
        json={"is_active": False},
        headers=admin_headers,
    )
    assert resp.status_code == 200 and resp.json()["user"]["is_active"] is False

    assert client.get("/me", headers=student_headers).status_code == 401
    login = client.post(
        "/auth/login",
        data={"username": student_payload["email"], "password": student_payload["password"]},
    )
    assert login.status_code == 403
