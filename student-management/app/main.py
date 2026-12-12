from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.database import Base, engine
from app.routers import auth, courses, enrollments, me, students


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Convenient for development. For production, manage the schema with Alembic migrations.
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title="Student Management System", version="1.0.0", lifespan=lifespan)

app.include_router(auth.router)
app.include_router(me.router)
app.include_router(students.router)
app.include_router(courses.router)
app.include_router(enrollments.router)


@app.get("/health", tags=["meta"])
def health():
    return {"status": "ok"}
