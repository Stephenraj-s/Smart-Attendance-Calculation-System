
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from backend.app.database.connection import SessionLocal
from backend.app.models.user import User
from backend.app.models.employee import Employee
from backend.app.schemas.user import (
    UserCreate,
    UserResponse,
    TokenResponse
)
from backend.app.core.security import (
    hash_password,
    verify_password,
    create_access_token
)

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)


# ==========================================
# DATABASE SESSION
# ==========================================

def get_db():
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()


# ==========================================
# USER REGISTRATION
# ==========================================

@router.post("/register", response_model=UserResponse)
def register_user(
    user: UserCreate,
    db: Session = Depends(get_db)
):

    # Check employee exists
    employee = db.query(Employee).filter(
        Employee.id == user.employee_id
    ).first()

    if not employee:
        raise HTTPException(
            status_code=404,
            detail="Employee not found"
        )

    if not employee.is_active:
        raise HTTPException(
            status_code=400,
            detail="Employee account is inactive"
        )

    # Check duplicate username, email or employee
    existing_user = db.query(User).filter(
        (User.username == user.username) |
        (User.email == user.email) |
        (User.employee_id == user.employee_id)
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=400,
            detail="Username, email or employee already registered"
        )

    # Create Employee account only
    new_user = User(
        employee_id=user.employee_id,
        username=user.username,
        email=user.email,
        hashed_password=hash_password(user.password),
        role="Employee",
        is_active=True
    )

    try:
        db.add(new_user)
        db.commit()
        db.refresh(new_user)

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="User registration failed"
        )

    return new_user


# ==========================================
# USER LOGIN
# ==========================================

@router.post("/login", response_model=TokenResponse)
def login_user(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):

    user = db.query(User).filter(
        User.username == form_data.username
    ).first()

    # Verify credentials
    if not user or not verify_password(
        form_data.password,
        user.hashed_password
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid username or password",
            headers={"WWW-Authenticate": "Bearer"}
        )

    # Check account status
    if not user.is_active:
        raise HTTPException(
            status_code=403,
            detail="User account is inactive"
        )

    # Check linked employee status
    employee = db.query(Employee).filter(
        Employee.id == user.employee_id
    ).first()

    if not employee or not employee.is_active:
        raise HTTPException(
            status_code=403,
            detail="Employee account is inactive or unavailable"
        )

    # Generate JWT token
    access_token = create_access_token(
        {
            "sub": user.username,
            "role": user.role
        }
    )

    return {
        "access_token": access_token,
        "token_type": "bearer"
    }

