
from pydantic import BaseModel
from datetime import datetime
from typing import Optional


class BreakResponse(BaseModel):
    id: int
    attendance_id: int
    break_start: datetime
    break_end: Optional[datetime] = None
    duration_minutes: float

    class Config:
        from_attributes = True
