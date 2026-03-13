from pydantic import BaseModel

class LoginIn(BaseModel):
    matric: str
    pin: str

class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"