from datetime import datetime
from sqlalchemy import String, LargeBinary, DateTime, ForeignKey, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base


class FingerprintTemplate(Base):
    __tablename__ = "fingerprint_templates"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    matric: Mapped[str] = mapped_column(
        String(32),
        ForeignKey("students.matric"),
        unique=True,
        index=True,
        nullable=False,
    )
    template: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    student = relationship("Student", back_populates="fingerprint_template")