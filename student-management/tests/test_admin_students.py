def test_student_cannot_use_admin_endpoints(client, student_headers):
    assert client.get("/admin/students", headers=student_headers).status_code == 403
    assert client.get("/admin/enrollments", headers=student_headers).status_code == 403


def test_admin_endpoints_require_authentication(client):
    assert client.get("/admin/students").status_code == 401


def test_admin_creates_student(client, admin_headers):
    resp = client.post(
        "/admin/students",
        headers=admin_headers,
        json={
            "email": "bob@example.com",
            "password": "Passw0rd!!",
            "first_name": "Bob",
            "last_name": "Reyes",
            "year_level": 3,
        },
    )
    assert resp.status_code == 201
    assert resp.json()["year_level"] == 3


def test_admin_lists_and_searches_students(client, admin_headers, registered_student):
    client.post(
        "/admin/students",
        headers=admin_headers,
        json={"email": "bob@example.com", "password": "Passw0rd!!", "first_name": "Bob", "last_name": "Reyes"},
    )
    everyone = client.get("/admin/students", headers=admin_headers).json()
    assert len(everyone) == 2

    by_name = client.get("/admin/students", params={"search": "alice"}, headers=admin_headers).json()
    assert [s["first_name"] for s in by_name] == ["Alice"]

    by_email = client.get("/admin/students", params={"search": "bob@"}, headers=admin_headers).json()
    assert [s["first_name"] for s in by_email] == ["Bob"]

    page = client.get("/admin/students", params={"limit": 1, "skip": 1}, headers=admin_headers).json()
    assert len(page) == 1


def test_admin_gets_student_and_404(client, admin_headers, registered_student):
    ok = client.get(f"/admin/students/{registered_student['id']}", headers=admin_headers)
    assert ok.status_code == 200 and ok.json()["last_name"] == "Nguyen"
    assert client.get("/admin/students/9999", headers=admin_headers).status_code == 404


def test_admin_updates_student(client, admin_headers, registered_student):
    resp = client.patch(
        f"/admin/students/{registered_student['id']}",
        headers=admin_headers,
        json={"program": "Mathematics", "year_level": 2, "first_name": None},
    )
    body = resp.json()
    assert resp.status_code == 200
    assert body["program"] == "Mathematics"
    assert body["year_level"] == 2
    assert body["first_name"] == "Alice"  # explicit null ignored for required fields


def test_admin_deletes_student(client, admin_headers, student_payload, registered_student):
    sid = registered_student["id"]
    assert client.delete(f"/admin/students/{sid}", headers=admin_headers).status_code == 204
    assert client.get(f"/admin/students/{sid}", headers=admin_headers).status_code == 404
    login = client.post(
        "/auth/login",
        data={"username": student_payload["email"], "password": student_payload["password"]},
    )
    assert login.status_code == 401
