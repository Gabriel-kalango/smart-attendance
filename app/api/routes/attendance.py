from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from sqlalchemy.orm import Session
from datetime import datetime
import numpy as np

from app.api.deps import get_db, get_current_matric
from app.core.config import settings
from app.core.security import verify_pin
from app.core.face import extract_face_embedding, cosine_similarity

from app.models.student import Student
from app.models.attendance_session import AttendanceSession
from app.models.attendance_record import AttendanceRecord
from app.models.face_template import FaceTemplate
from app.schemas.attendance import MarkWithPinIn, AttendanceOut

router = APIRouter(prefix="/attendance", tags=["attendance"])

def _check_session_rules(db: Session, session_id: int):
    sess = db.query(AttendanceSession).filter(AttendanceSession.id == session_id).first()
    if not sess:
        raise HTTPException(status_code=404, detail="Session not found")

    if not sess.is_open:
        raise HTTPException(status_code=403, detail="Session is closed")

    now = datetime.now()
    if now < sess.start_time or now > sess.end_time:
        raise HTTPException(status_code=403, detail="Outside session time window")

    return sess

def _prevent_duplicate(db: Session, session_id: int, matric: str):
    existing = (
        db.query(AttendanceRecord)
        .filter(AttendanceRecord.session_id == session_id, AttendanceRecord.matric == matric)
        .first()
    )
    if existing:
        raise HTTPException(status_code=409, detail="Attendance already marked for this session")

@router.post("/mark-with-pin/{session_id}", response_model=AttendanceOut)
def mark_with_pin(session_id: int, body: MarkWithPinIn, db: Session = Depends(get_db)):
    _check_session_rules(db, session_id)

    student = db.query(Student).filter(Student.matric == body.matric).first()
    if not student:
        raise HTTPException(status_code=401, detail="Invalid credentials")

    if not verify_pin(body.pin, student.pin_hash):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    _prevent_duplicate(db, session_id, body.matric)

    rec = AttendanceRecord(
        session_id=session_id,
        matric=body.matric,
        status=body.status,
        method="pin",
        similarity_score=0.0,
        threshold_used=0.0,
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return rec


@router.post("/mark-with-face/{session_id}", response_model=AttendanceOut)
async def mark_with_face(
    session_id: int,
    image: UploadFile = File(...),
    status: str = "present",
    db: Session = Depends(get_db),
):
    _check_session_rules(db, session_id)

    img_bytes = await image.read()
    live_emb = extract_face_embedding(img_bytes)

    templates = db.query(FaceTemplate).all()

    if not templates:
        raise HTTPException(status_code=404, detail="No enrolled faces in system")

    best_score = 0.0
    best_match = None

    for template in templates:
        saved_emb = np.frombuffer(template.embedding, dtype=np.float32)
        score = cosine_similarity(live_emb, saved_emb)

        if score > best_score:
            best_score = score
            best_match = template

    threshold = settings.FACE_THRESHOLD

    if not best_match or best_score < threshold:
        raise HTTPException(status_code=403, detail="No matching face found")

    matric = best_match.matric

    _prevent_duplicate(db, session_id, matric)

    rec = AttendanceRecord(
        session_id=session_id,
        matric=matric,
        status=status,
        method="face",
        similarity_score=float(best_score),
        threshold_used=float(threshold),
    )

    db.add(rec)
    db.commit()
    db.refresh(rec)

    return rec