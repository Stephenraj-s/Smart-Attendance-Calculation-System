
from sqlalchemy import Column, Integer, ForeignKey, DateTime, Float
from sqlalchemy.orm import relationship

from backend.app.database.connection import Base


class AttendanceBreak(Base):
    __tablename__ = "attendance_breaks"

    id = Column(Integer, primary_key=True, index=True)

    attendance_id = Column(
        Integer,
        ForeignKey("attendance.id"),
        nullable=False
    )

    break_start = Column(DateTime, nullable=False)

    break_end = Column(DateTime, nullable=True)

    duration_minutes = Column(Float, default=0.0)

    attendance = relationship(
        "Attendance",
        back_populates="breaks"
    )
