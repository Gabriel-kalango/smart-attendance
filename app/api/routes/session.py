from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.api.deps import get_db
from app.models.course import Course
from app.models.attendance_session import AttendanceSession
from app.schemas.session import SessionCreate, SessionOut
from datetime import datetime, timedelta

router = APIRouter(prefix="/sessions", tags=["sessions"])


@router.post("", response_model=SessionOut)
def create_session(body: SessionCreate, db: Session = Depends(get_db)):
    course = db.query(Course).filter(Course.id == body.course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")

    start_time = datetime(
        body.session_date.year,
        body.session_date.month,
        body.session_date.day,
        body.start_hour,
        body.start_minute,
    )

    end_time = start_time + timedelta(minutes=body.duration_minutes)

    sess = AttendanceSession(
        course_id=body.course_id,
        title=body.title.strip(),
        start_time=start_time,
        end_time=end_time,
        is_open=True,
    )

    db.add(sess)
    db.commit()
    db.refresh(sess)
    return sess

@router.post("/{session_id}/close", response_model=SessionOut)
def close_session(session_id: int, db: Session = Depends(get_db)):
    sess = db.query(AttendanceSession).filter(AttendanceSession.id == session_id).first()
    if not sess:
        raise HTTPException(status_code=404, detail="Session not found")
    sess.is_open = False
    db.commit()
    db.refresh(sess)
    return sess

@router.get("", response_model=list[SessionOut])
def list_sessions(db: Session = Depends(get_db)):
    return db.query(AttendanceSession).order_by(AttendanceSession.start_time.desc()).all()