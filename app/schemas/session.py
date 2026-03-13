from pydantic import BaseModel,Field
from datetime import datetime,date


class SessionCreate(BaseModel):
    course_id: int
    title: str = ""
    session_date: date
    start_hour: int = Field(..., ge=0, le=23)
    start_minute: int = Field(..., ge=0, le=59)
    duration_minutes: int = Field(..., ge=1, le=600)  

class SessionOut(BaseModel):
    id: int
    course_id: int
    title: str
    start_time: datetime
    end_time: datetime
    is_open: bool

    class Config:
        from_attributes = True