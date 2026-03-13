from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from sqlalchemy.orm import Session
from app.api.deps import get_db, get_current_matric
from app.models.face_template import FaceTemplate
from app.core.face import extract_face_embedding

router = APIRouter(prefix="/face", tags=["face"])

@router.post("/enroll")
async def enroll_face(
    image: UploadFile = File(...),
    db: Session = Depends(get_db),
    matric: str = Depends(get_current_matric),
):
    img_bytes = await image.read()
    emb = extract_face_embedding(img_bytes)
    emb_bytes = emb.tobytes()

    existing = db.query(FaceTemplate).filter(FaceTemplate.matric == matric).first()
    if existing:
        existing.embedding = emb_bytes
    else:
        db.add(FaceTemplate(matric=matric, embedding=emb_bytes))

    db.commit()
    return {"ok": True, "message": "Face enrolled", "matric": matric}