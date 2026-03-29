from fastapi import FastAPI
from app.db.session import engine
from app.db.base import Base

from app.api.routes.auth import router as auth_router
from app.api.routes.student import router as students_router
from app.api.routes.course import router as courses_router
from app.api.routes.session import router as sessions_router
from app.api.routes.face import router as face_router
from app.api.routes.attendance import router as attendance_router
from app.api.routes.voice import router as voice_router
from app.api.routes.fingerprint import router as fingerprint_router

app = FastAPI(title="Smart Attendance System")

@app.on_event("startup")
def on_startup():
    Base.metadata.create_all(bind=engine)

app.include_router(auth_router)
app.include_router(students_router)
app.include_router(courses_router)
app.include_router(sessions_router)
app.include_router(face_router)
app.include_router(attendance_router)
app.include_router(voice_router)
app.include_router(fingerprint_router)
@app.get("/")
def root():
    return {"ok": True, "message": "Smart Attendance API is running"}