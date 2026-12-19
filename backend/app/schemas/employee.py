
from pydantic import BaseModel, EmailStr, Field
from datetime import date


class EmployeeCreate(BaseModel):
    employee_code: str
    full_name: str
    email: EmailStr
    department: str
    designation: str
    joining_date: date


class AdminEmployeeCreate(EmployeeCreate):
    username: str = Field(min_length=3)
    password: str = Field(min_length=8)


class EmployeeResponse(BaseModel):
    id: int
    employee_code: str
    full_name: str
    email: EmailStr
    department: str
    designation: str
    is_active: bool
    joining_date: date

    class Config:
        from_attributes = True
