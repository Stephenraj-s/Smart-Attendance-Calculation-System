from sqlalchemy import Column, Integer, String, Time, Boolean

from backend.app.database.connection import Base

class Shift(Base):
    __tablename__ = "shifts"

    id = Column(Integer, primary_key=True, index=True)

    shift_name = Column(String(50), unique=True, nullable=False)

    start_time = Column(Time, nullable=False)

    end_time = Column(Time, nullable=False)

    grace_period_minutes = Column(Integer, default=15)

    is_active = Column(Boolean, default=True)