from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.core.security import decode_token

bearer = HTTPBearer()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def get_current_matric(credentials: HTTPAuthorizationCredentials = Depends(bearer)) -> str:
    token = credentials.credentials
    try:
        payload = decode_token(token)
        matric = payload.get("sub")
        if not matric:
            raise ValueError("missing sub")
        return matric
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid or expired token")