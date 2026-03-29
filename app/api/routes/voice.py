from fastapi import APIRouter, Depends, UploadFile, File
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_current_matric
from app.models.voice_template import VoiceTemplate
from app.core.voice import extract_voice_embedding

router = APIRouter(prefix="/voice", tags=["voice"])


@router.post("/enroll")
async def enroll_voice(
    audio: UploadFile = File(...),
    db: Session = Depends(get_db),
    matric: str = Depends(get_current_matric),
):
    audio_bytes = await audio.read()
    emb = extract_voice_embedding(audio_bytes)
    emb_bytes = emb.tobytes()

    existing = db.query(VoiceTemplate).filter(VoiceTemplate.matric == matric).first()
    if existing:
        existing.embedding = emb_bytes
    else:
        db.add(VoiceTemplate(matric=matric, embedding=emb_bytes))

    db.commit()
    return {"ok": True, "message": "Voice enrolled", "matric": matric}