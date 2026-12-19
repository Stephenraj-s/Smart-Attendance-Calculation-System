from pydantic import BaseModel, EmailStr


class UserCreate(BaseModel):
    employee_id: int
    username: str
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    id: int
    employee_id: int
    username: str
    email: EmailStr
    role: str
    is_active: bool

    class Config:
        from_attributes = True


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"