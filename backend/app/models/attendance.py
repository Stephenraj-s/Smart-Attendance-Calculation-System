
from sqlalchemy import Column, Integer, Date, Time, ForeignKey, String, Float
from sqlalchemy.orm import relationship

from backend.app.database.connection import Base
class Attendance(Base):
    __tablename__ = "attendance"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    employee_id = Column(
        Integer,
        ForeignKey("employees.id"),
        nullable=False
    )

    attendance_date = Column(
        Date,
        nullable=False
    )

    check_in = Column(
        Time,
        nullable=True
    )

    check_out = Column(
        Time,
        nullable=True
    )

    total_hours = Column(
        Float,
        default=0.0
    )

    status = Column(
        String(20),
        default="Present"
    )

    # Employee relationship
    employee = relationship("Employee")

    # Attendance break relationship
    breaks = relationship(
        "AttendanceBreak",
        back_populates="attendance",
        cascade="all, delete-orphan"
    )
