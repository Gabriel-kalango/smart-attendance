from pydantic import BaseModel

class FaceVerifyOut(BaseModel):
    ok: bool
    match: bool
    score: float
    threshold: float