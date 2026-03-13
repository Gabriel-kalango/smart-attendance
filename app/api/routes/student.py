from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.api.deps import get_db
from app.models.student import Student
from app.schemas.student import StudentCreate, StudentOut
from app.core.security import hash_pin

router = APIRouter(prefix="/students", tags=["students"])

@router.post("/register", response_model=StudentOut)
def register_student(body: StudentCreate, db: Session = Depends(get_db)):
    existing = db.query(Student).filter(Student.matric == body.matric).first()
    if existing:
        raise HTTPException(status_code=409, detail="Matric already registered")

    student = Student(
        matric=body.matric.strip(),
        name=body.name.strip(),
        pin_hash=hash_pin(body.pin),
    )
    db.add(student)
    db.commit()
    db.refresh(student)
    return student