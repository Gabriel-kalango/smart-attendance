from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.api.deps import get_db
from app.models.course import Course
from app.schemas.course import CourseCreate, CourseOut

router = APIRouter(prefix="/courses", tags=["courses"])

@router.post("", response_model=CourseOut)
def create_course(body: CourseCreate, db: Session = Depends(get_db)):
    code = body.code.strip().upper()
    exists = db.query(Course).filter(Course.code == code).first()
    if exists:
        raise HTTPException(status_code=409, detail="Course code already exists")

    course = Course(code=code, title=body.title.strip())
    db.add(course)
    db.commit()
    db.refresh(course)
    return course

@router.get("", response_model=list[CourseOut])
def list_courses(db: Session = Depends(get_db)):
    return db.query(Course).order_by(Course.code.asc()).all()