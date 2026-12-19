from pydantic import BaseModel
from datetime import time


class ShiftCreate(BaseModel):
    shift_name: str
    start_time: time
    end_time: time
    grace_period_minutes: int = 15


class ShiftResponse(BaseModel):
    id: int
    shift_name: str
    start_time: time
    end_time: time
    grace_period_minutes: int
    is_active: bool

    class Config:
        from_attributes = True