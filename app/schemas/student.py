from pydantic import BaseModel

class StudentCreate(BaseModel):
    matric: str
    name: str
    pin: str

class StudentOut(BaseModel):
    matric: str
    name: str

    class Config:
        from_attributes = True