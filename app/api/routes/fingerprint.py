from fastapi import APIRouter, Depends, UploadFile, File
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_current_matric
from app.models.fingerprint_template import FingerprintTemplate
from app.core.fingerprint import extract_fingerprint_template

router = APIRouter(prefix="/fingerprint", tags=["fingerprint"])


@router.post("/enroll")
async def enroll_fingerprint(
    image: UploadFile = File(...),
    db: Session = Depends(get_db),
    matric: str = Depends(get_current_matric),
):
    image_bytes = await image.read()
    template = extract_fingerprint_template(image_bytes)
    template_bytes = template.tobytes()

    existing = db.query(FingerprintTemplate).filter(FingerprintTemplate.matric == matric).first()
    if existing:
        existing.template = template_bytes
    else:
        db.add(FingerprintTemplate(matric=matric, template=template_bytes))

    db.commit()
    return {"ok": True, "message": "Fingerprint enrolled", "matric": matric}