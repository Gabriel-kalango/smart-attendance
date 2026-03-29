from sqlalchemy import String, DateTime
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import datetime
from app.db.base import Base

class Student(Base):
    __tablename__ = "students"

    matric: Mapped[str] = mapped_column(String(32), primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    pin_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    face_template = relationship("FaceTemplate", back_populates="student", uselist=False)
    voice_template = relationship("VoiceTemplate", back_populates="student", uselist=False)
    fingerprint_template = relationship("FingerprintTemplate", back_populates="student", uselist=False)