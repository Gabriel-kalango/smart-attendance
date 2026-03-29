from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException
from sqlalchemy.orm import Session
from datetime import datetime
import numpy as np

from app.api.deps import get_db
from app.core.config import settings
from app.core.security import verify_pin
from app.core.face import extract_face_embedding, cosine_similarity

from app.models.student import Student
from app.models.course import Course
from app.models.attendance_session import AttendanceSession
from app.models.attendance_record import AttendanceRecord
from app.models.face_template import FaceTemplate
from app.schemas.attendance import AttendanceOut
from sqlalchemy import func
from app.models.voice_template import VoiceTemplate
from app.models.fingerprint_template import FingerprintTemplate
from app.core.voice import extract_voice_embedding, cosine_similarity as voice_similarity
from app.core.fingerprint import extract_fingerprint_template, minutiae_match_score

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
        .filter(
            AttendanceRecord.session_id == session_id,
            AttendanceRecord.matric == matric
        )
        .first()
    )
    if existing:
        raise HTTPException(status_code=409, detail="Attendance already marked for this session")


@router.post("/verify-all/{session_id}", response_model=AttendanceOut)
async def verify_all_and_mark(
    session_id: int,
    matric: str = Form(...),
    pin: str = Form(...),
    status: str = Form("present"),
    face_image: UploadFile = File(...),
    voice_audio: UploadFile = File(...),
    fingerprint_image: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    _check_session_rules(db, session_id)

    student = db.query(Student).filter(Student.matric == matric).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    if not verify_pin(pin, student.pin_hash):
        raise HTTPException(status_code=401, detail="Invalid PIN")

    _prevent_duplicate(db, session_id, matric)

    # FACE
    face_template = db.query(FaceTemplate).filter(FaceTemplate.matric == matric).first()
    if not face_template:
        raise HTTPException(status_code=404, detail="Face not enrolled")

    face_bytes = await face_image.read()
    live_face = extract_face_embedding(face_bytes)
    saved_face = np.frombuffer(face_template.embedding, dtype=np.float32)

    face_score = cosine_similarity(live_face, saved_face)
    if face_score < settings.FACE_THRESHOLD:
        raise HTTPException(status_code=403, detail=f"Face verification failed: {face_score:.4f}")

    # VOICE
    voice_template = db.query(VoiceTemplate).filter(VoiceTemplate.matric == matric).first()
    if not voice_template:
        raise HTTPException(status_code=404, detail="Voice not enrolled")

    voice_bytes = await voice_audio.read()
    live_voice = extract_voice_embedding(voice_bytes)
    saved_voice = np.frombuffer(voice_template.embedding, dtype=np.float32)

    voice_score = voice_similarity(live_voice, saved_voice)
    voice_threshold = 0.85
    if voice_score < voice_threshold:
        raise HTTPException(status_code=403, detail=f"Voice verification failed: {voice_score:.4f}")

    # FINGERPRINT
    fingerprint_template = db.query(FingerprintTemplate).filter(FingerprintTemplate.matric == matric).first()
    if not fingerprint_template:
        raise HTTPException(status_code=404, detail="Fingerprint not enrolled")

    fp_bytes = await fingerprint_image.read()
    live_fp = extract_fingerprint_template(fp_bytes)
    saved_fp = np.frombuffer(fingerprint_template.template, dtype=np.float32)

    fp_score = minutiae_match_score(live_fp, saved_fp)
    fp_threshold = 0.90
    if fp_score < fp_threshold:
        raise HTTPException(status_code=403, detail=f"Fingerprint verification failed: {fp_score:.4f}")

    rec = AttendanceRecord(
        session_id=session_id,
        matric=matric,
        status=status,
        method="pin+face+voice+fingerprint",
        similarity_score=float(face_score),
        threshold_used=float(settings.FACE_THRESHOLD),
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)

    return rec