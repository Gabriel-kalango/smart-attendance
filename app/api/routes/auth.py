from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.models.student import Student
from app.schemas.auth import LoginIn, TokenOut
from app.core.security import verify_pin, create_access_token

router = APIRouter(prefix="/auth", tags=["auth"])

@router.post("/login", response_model=TokenOut)
def login(body: LoginIn, db: Session = Depends(get_db)):
    student = db.query(Student).filter(Student.matric == body.matric).first()
    if not student:
        raise HTTPException(status_code=401, detail="Invalid credentials")

    if not verify_pin(body.pin, student.pin_hash):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    token = create_access_token({"sub": student.matric})
    return TokenOut(access_token=token)