from pydantic import BaseModel
from datetime import datetime

class MarkWithPinIn(BaseModel):
    matric: str
    pin: str
    status: str = "present"

class AttendanceOut(BaseModel):
    id: int
    session_id: int
    matric: str
    status: str
    marked_at: datetime
    method: str
    similarity_score: float
    threshold_used: float

    class Config:
        from_attributes = True