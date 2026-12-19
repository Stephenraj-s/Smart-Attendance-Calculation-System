
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from jose import JWTError

from backend.app.database.connection import SessionLocal
from backend.app.models.user import User
from backend.app.models.employee import Employee
from backend.app.core.security import decode_access_token


oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/auth/login"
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
# GET CURRENT AUTHENTICATED USER
# ==========================================

def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
):

    credentials_exception = HTTPException(
        status_code=401,
        detail="Invalid or expired authentication token",
        headers={"WWW-Authenticate": "Bearer"}
    )

    try:
        payload = decode_access_token(token)

        username = payload.get("sub")

        if not username:
            raise credentials_exception

    except JWTError:
        raise credentials_exception

    user = db.query(User).filter(
        User.username == username
    ).first()

    if not user or not user.is_active:
        raise credentials_exception

    employee = db.query(Employee).filter(
        Employee.id == user.employee_id
    ).first()

    if not employee or not employee.is_active:
        raise credentials_exception

    return user


# ==========================================
# EMPLOYEE ROLE PROTECTION
# ==========================================

def require_employee(
    current_user: User = Depends(get_current_user)
):

    if current_user.role != "Employee":
        raise HTTPException(
            status_code=403,
            detail="Employee access required"
        )

    return current_user


# ==========================================
# ADMIN ROLE PROTECTION
# ==========================================

def require_admin(
    current_user: User = Depends(get_current_user)
):

    if current_user.role != "Admin":
        raise HTTPException(
            status_code=403,
            detail="Admin access required"
        )

    return current_user
    