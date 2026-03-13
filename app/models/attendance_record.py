from sqlalchemy import Integer, DateTime, ForeignKey, String, UniqueConstraint, Float
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import datetime
from app.db.base import Base

class AttendanceRecord(Base):
    __tablename__ = "attendance_records"

    __table_args__ = (
        UniqueConstraint("session_id", "matric", name="uq_session_student"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    session_id: Mapped[int] = mapped_column(ForeignKey("attendance_sessions.id"), index=True, nullable=False)
    matric: Mapped[str] = mapped_column(String(32), index=True, nullable=False)

    status: Mapped[str] = mapped_column(String(20), default="present", nullable=False)
    marked_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    similarity_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    threshold_used: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    method: Mapped[str] = mapped_column(String(10), default="pin", nullable=False)  # pin or face

    session = relationship("AttendanceSession", back_populates="records")