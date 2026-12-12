> **📝 Before publishing:** replace every placeholder — repository URL (`[YOUR-USERNAME]/[YOUR-REPO]`), badge links, screenshots, author/contact info, and the license. Search for `TODO` and `[YOUR-` to find them all, then delete this note.

# Student Management System API

> A secure, role-based REST API for managing student records and academic information, built with FastAPI and PostgreSQL.

<!-- TODO: update badge URLs with your repository details -->
![Python](https://img.shields.io/badge/python-3.11%2B-blue?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115%2B-009688?logo=fastapi&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-336791?logo=postgresql&logoColor=white)
![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-2.0-red)
![Tests](https://img.shields.io/badge/tests-41%20passed-brightgreen)
![License](https://img.shields.io/badge/license-MIT-lightgrey)
<!-- TODO: once CI exists, swap the static "tests" badge for:
![CI](https://github.com/[YOUR-USERNAME]/[YOUR-REPO]/actions/workflows/ci.yml/badge.svg) -->

---

## 📑 Table of Contents

- [Project Overview](#-project-overview)
- [Features](#-features)
- [Tech Stack](#-tech-stack)
- [Installation](#-installation)
- [Usage](#-usage)
- [API Endpoints](#-api-endpoints)
- [Project Structure](#-project-structure)
- [Testing](#-testing)
- [Deployment](#-deployment)
- [Future Improvements](#-future-improvements)
- [Contributing](#-contributing)
- [License](#-license)
- [Acknowledgements / Contact](#-acknowledgements--contact)

---

## 📌 Project Overview

The Student Management System API is a RESTful backend that handles student registration, authentication, and academic records. Students sign up, log in, and view their own courses, grades, and GPA; administrators manage student accounts, the course catalogue, and enrollments. It is aimed at schools and training programs that need a clean, well-tested API foundation, and doubles as a reference implementation of FastAPI with SQLAlchemy 2.0, Pydantic v2, and JWT role-based access control.

![Swagger UI screenshot](docs/images/swagger-ui.png)
*<!-- TODO: replace with a real screenshot of the /docs page (this image does not exist yet) -->*

---

## ✨ Features

**🔐 Authentication & Security**
- Self-registration for students and OAuth2 password-flow login that returns a JWT
- Passwords hashed with bcrypt; login timing is equalized so it doesn't reveal which emails exist
- Role-based access control (`student` / `admin`) enforced through reusable FastAPI dependencies
- Roles and account status are checked against the database on every request, so deactivating a user takes effect immediately

**🎓 Student Self-Service**
- View own profile, enrollments (optionally filtered by semester), and a full academic record
- Automatic credit-weighted GPA and credits-earned calculation
- Students can only ever see their own data — the student is resolved from the token, never from a URL parameter

**🛠 Administrator Capabilities**
- Full CRUD on student records, with search and pagination
- Activate or deactivate accounts
- Manage the course catalogue (unique, normalized course codes)
- Enroll students in courses per semester and record or clear scores
- View any student's academic record

**⚙️ Engineering**
- Request and response validation with Pydantic v2 (email, password length, score range, semester format)
- Modular routers, a thin service layer, and pure, unit-tested grading logic
- Automated pytest suite covering authentication, authorization, CRUD, and grading rules

---

## 🧰 Tech Stack

| Layer | Technology |
|---|---|
| Language | Python 3.11+ |
| Web framework | [FastAPI](https://fastapi.tiangolo.com/) |
| Database | PostgreSQL 16 (via `psycopg` 3) |
| ORM | SQLAlchemy 2.0 (typed `Mapped` models) |
| Validation | Pydantic v2 + `pydantic-settings` |
| Authentication | JWT (`PyJWT`), OAuth2 password flow, bcrypt |
| Testing | pytest, FastAPI `TestClient` (httpx) |
| Server | Uvicorn |
| Tooling | Docker Compose (local database) |

---

## 📦 Installation

### Prerequisites

- Python 3.11 or newer
- PostgreSQL 14+ (or Docker, to use the bundled Compose file)
- Git

### Steps

```bash
# 1. Clone the repository
git clone https://github.com/[YOUR-USERNAME]/[YOUR-REPO].git
cd [YOUR-REPO]

# 2. Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# 3. Install dependencies (includes test tools)
pip install -r requirements-dev.txt

# 4. Start PostgreSQL (skip if you already have a server running)
docker compose up -d

# 5. Configure environment variables
cp .env.example .env
```

Edit `.env`:

```env
DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/student_db
SECRET_KEY=replace-me-with-a-long-random-string
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
BCRYPT_ROUNDS=12
```

Generate a strong secret key:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

> `SECRET_KEY` is required — the app refuses to start without it. Never commit your `.env` file.

Finally, create the first administrator (you will be prompted for a password):

```bash
python -m app.create_admin admin@school.edu
```

---

## 🚀 Usage

Start the development server:

```bash
uvicorn app.main:app --reload
```

Tables are created automatically on startup. The API is now available at `http://localhost:8000`.

| URL | Description |
|---|---|
| `/docs` | Interactive Swagger UI (click **Authorize** and log in with email + password) |
| `/redoc` | ReDoc documentation |
| `/health` | Liveness check |

### Getting started flow

**1. Register** a student account:

```bash
curl -X POST http://localhost:8000/auth/register \
  -H "Content-Type: application/json" \
  -d '{
        "email": "alice@example.com",
        "password": "Sup3rSecret!",
        "first_name": "Alice",
        "last_name": "Nguyen",
        "program": "Computer Science"
      }'
```

**2. Log in** to get a token (the login endpoint takes form data; `username` is the email):

```bash
curl -X POST http://localhost:8000/auth/login \
  -d "username=alice@example.com&password=Sup3rSecret!"
```

```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer"
}
```

**3. Call protected endpoints** with the token:

```bash
curl http://localhost:8000/me/academic-record \
  -H "Authorization: Bearer <access_token>"
```

```json
{
  "student": {
    "id": 1,
    "student_number": "2026-000001",
    "first_name": "Alice",
    "last_name": "Nguyen",
    "date_of_birth": null,
    "program": "Computer Science",
    "year_level": 1,
    "enrollment_year": 2026,
    "user": { "id": 2, "email": "alice@example.com", "role": "student", "is_active": true }
  },
  "enrollments": [
    {
      "id": 1,
      "student_id": 1,
      "semester": "2026-Fall",
      "score": 95.0,
      "letter_grade": "A",
      "grade_points": 4.0,
      "course": { "id": 1, "code": "CS101", "title": "Intro to CS", "credits": 3 }
    }
  ],
  "gpa": 4.0,
  "credits_earned": 3
}
```

Administrators follow the same login flow, then use the `/admin/*` endpoints to manage students, courses, and grades.

---

## 🔌 API Endpoints

Every route below is served from the application root. Interactive details live at `/docs`.

### Authentication

| Method | Endpoint | Description | Auth Required |
|---|---|---|---|
| `POST` | `/auth/register` | Register a new student account | No |
| `POST` | `/auth/login` | Log in with email and password; returns a JWT | No |

### Student Self-Service & Academic Info

| Method | Endpoint | Description | Auth Required |
|---|---|---|---|
| `GET` | `/me` | Current student's profile | Yes (student) |
| `GET` | `/me/enrollments` | Own enrollments; optional `?semester=2026-Fall` | Yes (student) |
| `GET` | `/me/academic-record` | Own enrollments, GPA, and credits earned | Yes (student) |
| `GET` | `/courses` | List the course catalogue | Yes (any user) |
| `GET` | `/courses/{course_id}` | Get one course | Yes (any user) |

### Admin — Student Records

| Method | Endpoint | Description | Auth Required |
|---|---|---|---|
| `POST` | `/admin/students` | Create a student account | Yes (admin) |
| `GET` | `/admin/students` | List students; supports `search`, `skip`, `limit` | Yes (admin) |
| `GET` | `/admin/students/{student_id}` | Get a student | Yes (admin) |
| `PATCH` | `/admin/students/{student_id}` | Update profile fields or activate/deactivate | Yes (admin) |
| `DELETE` | `/admin/students/{student_id}` | Delete a student, their login, and enrollments | Yes (admin) |
| `GET` | `/admin/students/{student_id}/academic-record` | View a student's academic record | Yes (admin) |

### Admin — Courses & Grades

| Method | Endpoint | Description | Auth Required |
|---|---|---|---|
| `POST` | `/courses` | Create a course | Yes (admin) |
| `PATCH` | `/courses/{course_id}` | Update title or credits | Yes (admin) |
| `DELETE` | `/courses/{course_id}` | Delete a course (blocked if it has enrollments) | Yes (admin) |
| `POST` | `/admin/enrollments` | Enroll a student in a course for a semester | Yes (admin) |
| `GET` | `/admin/enrollments` | List enrollments; filter by `student_id`, `course_id`, `semester` | Yes (admin) |
| `PATCH` | `/admin/enrollments/{enrollment_id}` | Record or clear a score (0–100) | Yes (admin) |
| `DELETE` | `/admin/enrollments/{enrollment_id}` | Remove an enrollment | Yes (admin) |

### Example: record a grade (admin)

```bash
curl -X PATCH http://localhost:8000/admin/enrollments/1 \
  -H "Authorization: Bearer <admin_access_token>" \
  -H "Content-Type: application/json" \
  -d '{"score": 85.5}'
```

```json
{
  "id": 1,
  "student_id": 1,
  "semester": "2026-Fall",
  "score": 85.5,
  "letter_grade": "B",
  "grade_points": 3.0,
  "course": { "id": 1, "code": "CS101", "title": "Intro to CS", "credits": 3 }
}
```

**Common status codes:** `401` missing/invalid/expired token · `403` wrong role or disabled account · `404` resource not found · `409` duplicate email, course code, or enrollment · `422` validation error.

**Grading scale:** 90+ = A (4.0), 80+ = B (3.0), 70+ = C (2.0), 60+ = D (1.0), below 60 = F (0.0). GPA is credit-weighted; credits are earned at a score of 60 or above. The scale is defined in `app/grading.py`.

---

## 📁 Project Structure

```text
.
├── app/
│   ├── main.py             # FastAPI app, router registration, startup
│   ├── config.py           # Settings loaded from environment / .env
│   ├── database.py         # SQLAlchemy engine, session factory, get_db dependency
│   ├── models.py           # ORM models: User, Student, Course, Enrollment
│   ├── schemas.py          # Pydantic request/response models
│   ├── security.py         # bcrypt hashing and JWT creation/decoding
│   ├── dependencies.py     # get_current_user, require_admin, get_current_student
│   ├── services.py         # Shared business logic (account creation, academic record)
│   ├── grading.py          # Pure functions: score -> letter grade, GPA, credits
│   ├── create_admin.py     # CLI to bootstrap the first administrator
│   └── routers/
│       ├── auth.py         # /auth: register, login
│       ├── me.py           # /me: student self-service
│       ├── students.py     # /admin/students: admin CRUD
│       ├── courses.py      # /courses: catalogue
│       └── enrollments.py  # /admin/enrollments: enrol and grade
├── tests/
│   ├── conftest.py         # Fixtures: in-memory DB, test client, auth helpers
│   ├── test_auth.py
│   ├── test_admin_students.py
│   ├── test_academics.py
│   └── test_grading.py
├── docker-compose.yml      # Local PostgreSQL
├── requirements.txt        # Runtime dependencies
├── requirements-dev.txt    # + pytest, httpx, pytest-cov
├── pytest.ini
└── .env.example            # Template for environment variables
```

---

## 🧪 Testing

```bash
pytest                 # run the full suite
pytest -v              # verbose output
pytest tests/test_auth.py -k expired   # a single file / keyword
```

Tests run against an in-memory SQLite database via a FastAPI dependency override, so **no PostgreSQL instance is required**. Test configuration is forced before the app imports, so tests can never touch a real database.

**What's covered**

- Registration (validation, duplicate emails, role-escalation attempts) and login
- Token handling: missing, malformed, expired, and deleted-user tokens; deactivated accounts
- Authorization: student vs. admin access on every protected route group
- Admin CRUD for students, courses, and enrollments, including search, pagination, and conflict rules
- Student data isolation and academic-record calculations
- Grading boundaries and GPA math (unit tests)

**Coverage report**

```bash
pytest --cov=app --cov-report=term-missing
pytest --cov=app --cov-report=html     # open htmlcov/index.html
```

---

## 🌐 Deployment

> The following is general guidance — adapt it to your platform. <!-- TODO: update with your actual deployment target and live URL, if any -->

- **Docker:** build an image and run it with a managed PostgreSQL instance. A minimal, illustrative `Dockerfile`:

  ```dockerfile
  FROM python:3.12-slim
  WORKDIR /app
  COPY requirements.txt .
  RUN pip install --no-cache-dir -r requirements.txt
  COPY app ./app
  CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
  ```

- **Gunicorn + Uvicorn workers** (VM or bare metal, behind Nginx/Caddy for TLS):

  ```bash
  pip install gunicorn
  gunicorn app.main:app -k uvicorn.workers.UvicornWorker -w 4 -b 0.0.0.0:8000
  ```

- **Cloud platforms:** Render, Railway, Fly.io, AWS (ECS/App Runner + RDS), or Google Cloud Run with Cloud SQL all work well with a containerized deployment.

**Production checklist:** set a long random `SECRET_KEY`, point `DATABASE_URL` at a managed database, serve over HTTPS only, restrict CORS to known origins if you add a frontend, and replace startup `create_all` with Alembic migrations.

---

## 🔮 Future Improvements

- [ ] Alembic database migrations
- [ ] Refresh tokens and token revocation
- [ ] Password reset and email verification
- [ ] Paginated response envelopes with total counts
- [ ] Rate limiting on authentication endpoints
- [ ] GitHub Actions CI (lint, test, coverage) and a Dockerfile for the API
- [ ] Attendance tracking and additional roles (e.g., teachers)
- [ ] Audit logging for admin actions
- [ ] Structured logging and metrics

---

## 🤝 Contributing

Contributions are welcome!

1. **Fork** the repository and clone your fork.
2. **Create a branch**: `git checkout -b feature/your-feature-name`
3. **Make your changes**, following the existing code style (type hints, small focused functions, routers kept thin).
4. **Add or update tests** — new behavior should come with pytest coverage, and `pytest` must pass.
5. **Commit** with a clear message and **push** your branch.
6. **Open a Pull Request** describing what changed and why.

For larger changes, please open an issue first to discuss the approach.

---

## 📄 License

This project is licensed under the **MIT License** — see the [LICENSE](LICENSE) file for details.
<!-- TODO: update with your chosen license and add a LICENSE file -->

---

## 💬 Acknowledgements / Contact

**Author:** [YOUR-NAME]
**GitHub:** [@YOUR-USERNAME](https://github.com/[YOUR-USERNAME])
**Email:** [YOUR-EMAIL]
<!-- TODO: update with your contact details and optional LinkedIn/portfolio links -->

Built with [FastAPI](https://fastapi.tiangolo.com/), [SQLAlchemy](https://www.sqlalchemy.org/), and [Pydantic](https://docs.pydantic.dev/).
