import pytest


@pytest.fixture()
def make_course(client, admin_headers):
    def _make(code="CS101", title="Intro to CS", credits=3):
        resp = client.post(
            "/courses",
            headers=admin_headers,
            json={"code": code, "title": title, "credits": credits},
        )
        assert resp.status_code == 201, resp.text
        return resp.json()

    return _make


def enroll(client, admin_headers, student_id, course_id, semester="2026-Fall", score=None):
    return client.post(
        "/admin/enrollments",
        headers=admin_headers,
        json={"student_id": student_id, "course_id": course_id, "semester": semester, "score": score},
    )


# ---------- courses ----------
def test_admin_manages_courses(client, admin_headers, make_course):
    course = make_course(code="cs101")
    assert course["code"] == "CS101"  # normalised
    assert client.post(
        "/courses", headers=admin_headers, json={"code": "CS101", "title": "Dup", "credits": 3}
    ).status_code == 409

    patched = client.patch(f"/courses/{course['id']}", headers=admin_headers, json={"credits": 4})
    assert patched.json()["credits"] == 4
    assert client.delete(f"/courses/{course['id']}", headers=admin_headers).status_code == 204
    assert client.get(f"/courses/{course['id']}", headers=admin_headers).status_code == 404


def test_students_can_read_but_not_write_courses(client, student_headers, make_course):
    course = make_course()
    assert client.get("/courses", headers=student_headers).json()[0]["code"] == "CS101"
    assert client.get(f"/courses/{course['id']}", headers=student_headers).status_code == 200
    body = {"code": "X1", "title": "Nope", "credits": 3}
    assert client.post("/courses", headers=student_headers, json=body).status_code == 403
    assert client.delete(f"/courses/{course['id']}", headers=student_headers).status_code == 403


def test_cannot_delete_course_with_enrollments(client, admin_headers, registered_student, make_course):
    course = make_course()
    enroll(client, admin_headers, registered_student["id"], course["id"])
    assert client.delete(f"/courses/{course['id']}", headers=admin_headers).status_code == 409


# ---------- enrollments ----------
def test_enrollment_rules(client, admin_headers, registered_student, make_course):
    course = make_course()
    sid, cid = registered_student["id"], course["id"]

    assert enroll(client, admin_headers, sid, cid).status_code == 201
    assert enroll(client, admin_headers, sid, cid).status_code == 409  # same semester
    assert enroll(client, admin_headers, sid, cid, semester="2027-Spring").status_code == 201  # retake
    assert enroll(client, admin_headers, 9999, cid).status_code == 404
    assert enroll(client, admin_headers, sid, 9999).status_code == 404
    assert enroll(client, admin_headers, sid, cid, semester="Fall 2026").status_code == 422
    assert enroll(client, admin_headers, sid, cid, semester="2028-Fall", score=101).status_code == 422


def test_admin_records_and_clears_score(client, admin_headers, registered_student, make_course):
    course = make_course()
    eid = enroll(client, admin_headers, registered_student["id"], course["id"]).json()["id"]

    resp = client.patch(f"/admin/enrollments/{eid}", headers=admin_headers, json={"score": 85.5})
    assert resp.json()["score"] == 85.5 and resp.json()["letter_grade"] == "B"

    resp = client.patch(f"/admin/enrollments/{eid}", headers=admin_headers, json={"score": None})
    assert resp.json()["score"] is None

    assert client.patch(f"/admin/enrollments/{eid}", headers=admin_headers, json={"score": 120}).status_code == 422
    assert client.delete(f"/admin/enrollments/{eid}", headers=admin_headers).status_code == 204
    assert client.patch("/admin/enrollments/9999", headers=admin_headers, json={"score": 50}).status_code == 404


def test_list_enrollments_filters(client, admin_headers, registered_student, make_course):
    a, b = make_course("CS101"), make_course("MA101", "Calculus", 4)
    sid = registered_student["id"]
    enroll(client, admin_headers, sid, a["id"], "2026-Fall")
    enroll(client, admin_headers, sid, b["id"], "2027-Spring")

    by_sem = client.get("/admin/enrollments", params={"semester": "2027-Spring"}, headers=admin_headers).json()
    assert [e["course"]["code"] for e in by_sem] == ["MA101"]
    by_course = client.get("/admin/enrollments", params={"course_id": a["id"]}, headers=admin_headers).json()
    assert len(by_course) == 1


# ---------- what students see ----------
def test_student_sees_own_profile(client, student_headers):
    resp = client.get("/me", headers=student_headers)
    assert resp.status_code == 200
    assert resp.json()["user"]["email"] == "alice@example.com"


def test_student_academic_record_with_gpa(
    client, admin_headers, student_headers, registered_student, make_course
):
    cs, ma = make_course("CS101", "Intro to CS", 3), make_course("MA101", "Calculus", 4)
    sid = registered_student["id"]
    enroll(client, admin_headers, sid, cs["id"], "2026-Fall", score=95)
    enroll(client, admin_headers, sid, ma["id"], "2026-Fall", score=75)
    enroll(client, admin_headers, sid, ma["id"], "2027-Spring")  # not graded yet

    resp = client.get("/me/academic-record", headers=student_headers)
    assert resp.status_code == 200
    record = resp.json()
    assert record["gpa"] == 2.86
    assert record["credits_earned"] == 7
    assert len(record["enrollments"]) == 3
    assert record["enrollments"][0]["letter_grade"] == "A"
    assert record["student"]["first_name"] == "Alice"

    only_fall = client.get("/me/enrollments", params={"semester": "2026-Fall"}, headers=student_headers)
    assert len(only_fall.json()) == 2

    # admins can see the same record for any student
    admin_view = client.get(f"/admin/students/{sid}/academic-record", headers=admin_headers)
    assert admin_view.json()["gpa"] == 2.86


def test_students_only_see_their_own_data(
    client, admin_headers, student_headers, registered_student, make_course, login
):
    client.post(
        "/auth/register",
        json={"email": "bob@example.com", "password": "Passw0rd!!", "first_name": "Bob", "last_name": "Reyes"},
    )
    bob_headers = login("bob@example.com", "Passw0rd!!")
    bob_id = client.get("/me", headers=bob_headers).json()["id"]
    course = make_course()
    enroll(client, admin_headers, registered_student["id"], course["id"], score=90)
    enroll(client, admin_headers, bob_id, course["id"], score=60)

    alice = client.get("/me/enrollments", headers=student_headers).json()
    bob = client.get("/me/enrollments", headers=bob_headers).json()
    assert [e["score"] for e in alice] == [90]
    assert [e["score"] for e in bob] == [60]


def test_admin_has_no_student_record(client, admin_headers):
    assert client.get("/me", headers=admin_headers).status_code == 403
    assert client.get("/me/academic-record", headers=admin_headers).status_code == 403


def test_deleting_student_removes_their_enrollments(
    client, admin_headers, registered_student, make_course
):
    course = make_course()
    enroll(client, admin_headers, registered_student["id"], course["id"])
    client.delete(f"/admin/students/{registered_student['id']}", headers=admin_headers)
    assert client.get("/admin/enrollments", headers=admin_headers).json() == []
    assert client.delete(f"/courses/{course['id']}", headers=admin_headers).status_code == 204
