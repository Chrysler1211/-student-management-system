# Student Management System

FastAPI + PostgreSQL + SQLAlchemy 2.0 + Pydantic v2, with JWT authentication.

## Quick start

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt

docker compose up -d                  # PostgreSQL on :5432
cp .env.example .env                  # then set SECRET_KEY
python -m app.create_admin admin@school.edu   # first administrator (prompts for password)
uvicorn app.main:app --reload
```

Interactive docs: <http://localhost:8000/docs> (use **Authorize** with your email + password).

Tables are created on startup (`create_all`) for convenience. For production, add Alembic migrations.

## Tests

```bash
pytest
```

Tests run against in-memory SQLite and override the DB dependency, so no Postgres is needed.
The code sticks to portable SQLAlchemy types, but run a smoke test against Postgres before deploying.

## Endpoints

| Area | Method & path | Access |
|---|---|---|
| Auth | `POST /auth/register` | public (always creates a student) |
| Auth | `POST /auth/login` (form: `username`=email, `password`) | public |
| Student | `GET /me`, `/me/enrollments?semester=`, `/me/academic-record` | student |
| Courses | `GET /courses`, `/courses/{id}` | any logged-in user |
| Courses | `POST/PATCH/DELETE /courses` | admin |
| Students | `POST/GET /admin/students`, `GET/PATCH/DELETE /admin/students/{id}`, `GET /admin/students/{id}/academic-record` | admin |
| Grades | `POST/GET /admin/enrollments`, `PATCH/DELETE /admin/enrollments/{id}` | admin |

## Layout

```
app/
  main.py          app + router registration
  config.py        settings from env / .env
  database.py      engine, session, get_db
  models.py        User, Student, Course, Enrollment
  schemas.py       Pydantic request/response models
  security.py      bcrypt hashing, JWT create/decode
  dependencies.py  get_current_user, require_admin, get_current_student
  services.py      shared business logic
  grading.py       score -> letter/GPA (pure functions)
  routers/         auth, me, students, courses, enrollments
  create_admin.py  CLI to bootstrap an admin
tests/             pytest suite (auth, admin CRUD, academics, grading)
```

## Design notes

- **Two tables for people:** `User` is the login identity (role: student/admin); `Student` is the academic profile. Admins have no student profile.
- **Authorization reads the DB, not the token:** the JWT carries only the user id, so deactivating or demoting someone takes effect immediately.
- **Self-registration can only make students.** Admins are created via the CLI.
- **Students never pass an id:** `/me/*` resolves the student from the token, so one student can't request another's records.
- **Grading scale:** 90/80/70/60 = A/B/C/D (4/3/2/1 points), below 60 = F. GPA is credit-weighted over graded enrollments; credits are earned at 60+. Edit `app/grading.py` to change the scale.
