
from pydantic import BaseModel
from datetime import date, time
from typing import Optional


class AttendanceResponse(BaseModel):
    id: int
    employee_id: int
    attendance_date: date
    check_in: Optional[time] = None
    check_out: Optional[time] = None
    total_hours: float
    status: str

    class Config:
        from_attributes = True
