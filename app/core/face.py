import numpy as np
import cv2
from fastapi import HTTPException
from insightface.app import FaceAnalysis

face_app = FaceAnalysis(name="buffalo_l")
face_app.prepare(ctx_id=-1, det_size=(640, 640))

def _read_image_bytes(image_bytes: bytes) -> np.ndarray:
    arr = np.frombuffer(image_bytes, dtype=np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if img is None:
        raise HTTPException(status_code=400, detail="Invalid image file")
    return img

def extract_face_embedding(image_bytes: bytes) -> np.ndarray:
    img = _read_image_bytes(image_bytes)
    faces = face_app.get(img)

    if not faces:
        raise HTTPException(status_code=400, detail="No face detected")

    faces.sort(
        key=lambda f: (f.bbox[2] - f.bbox[0]) * (f.bbox[3] - f.bbox[1]),
        reverse=True
    )
    emb = faces[0].embedding
    if emb is None or emb.size == 0:
        raise HTTPException(status_code=500, detail="Failed to extract embedding")

    emb = emb.astype(np.float32)
    emb = emb / np.linalg.norm(emb)
    return emb

def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    a = a / np.linalg.norm(a)
    b = b / np.linalg.norm(b)
    return float(np.dot(a, b))