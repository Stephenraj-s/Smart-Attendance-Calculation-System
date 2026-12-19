import os
from datetime import datetime, date, timedelta

from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from backend.app.database.connection import (
    SessionLocal,
    Base,
    engine
)

# ==========================================
# MODEL IMPORTS
# ==========================================

from backend.app.models.employee import Employee
from backend.app.models.attendance import Attendance
from backend.app.models.leave import Leave
from backend.app.models.shift import Shift
from backend.app.models.attendance_break import AttendanceBreak
from backend.app.models.user import User

# ==========================================
# SCHEMA IMPORTS
# ==========================================

from backend.app.schemas.employee import EmployeeCreate, EmployeeResponse
from backend.app.schemas.attendance import AttendanceResponse
from backend.app.schemas.leave import LeaveCreate, LeaveResponse
from backend.app.schemas.shift import ShiftCreate, ShiftResponse
from backend.app.schemas.attendance_break import BreakResponse

# ==========================================
# SECURITY IMPORTS
# ==========================================

from backend.app.core.dependencies import (
    get_current_user,
    require_admin
)

# ==========================================
# AUTHENTICATION ROUTER
# ==========================================

from backend.app.routers.auth import router as auth_router

# ==========================================
# DATABASE TABLE CREATION
# ==========================================

Base.metadata.create_all(bind=engine)

# ==========================================
# FASTAPI APPLICATION
# ==========================================

app = FastAPI(
    title="Enterprise Workforce Attendance System",
    version="1.0.0"
)

# ==========================================
# CORS CONFIGURATION
# ==========================================

frontend_origins = os.getenv(
    "FRONTEND_ORIGINS",
    "http://localhost:5173,http://127.0.0.1:5173"
)

allowed_origins = [
    origin.strip()
    for origin in frontend_origins.split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)

# ==========================================
# REGISTER AUTHENTICATION ROUTER
# ==========================================

app.include_router(auth_router)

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
# EMPLOYEE DATA ACCESS SECURITY
# ==========================================

def verify_employee_access(
    employee_id: int,
    current_user: User
):
    if current_user.role == "Admin":
        return

    if (
        current_user.role != "Employee"
        or current_user.employee_id != employee_id
    ):
        raise HTTPException(
            status_code=403,
            detail="You can access only your own records"
        )


# ==========================================
# HOME AND HEALTH APIs
# ==========================================

@app.get("/")
def root():
    return {
        "message": "Attendance API is running!"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }


# ==========================================
# EMPLOYEE MANAGEMENT APIs - ADMIN ONLY
# ==========================================

@app.post(
    "/employees",
    response_model=EmployeeResponse
)
def create_employee(
    employee: EmployeeCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    existing = db.query(Employee).filter(
        Employee.email == employee.email
    ).first()

    if existing:
        raise HTTPException(
            400,
            "Employee email already exists"
        )

    new_employee = Employee(
        **employee.model_dump()
    )

    db.add(new_employee)
    db.commit()
    db.refresh(new_employee)

    return new_employee


@app.get(
    "/employees",
    response_model=list[EmployeeResponse]
)
def get_employees(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    return db.query(Employee).all()


@app.get(
    "/employees/{employee_id}",
    response_model=EmployeeResponse
)
def get_employee(
    employee_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    verify_employee_access(
        employee_id,
        current_user
    )

    employee = db.query(Employee).filter(
        Employee.id == employee_id
    ).first()

    if not employee:
        raise HTTPException(
            404,
            "Employee not found"
        )

    return employee


# ==========================================
# ATTENDANCE CHECK-IN
# ==========================================

@app.post(
    "/attendance/check-in/{employee_id}",
    response_model=AttendanceResponse
)
def employee_check_in(
    employee_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    verify_employee_access(
        employee_id,
        current_user
    )

    employee = db.query(Employee).filter(
        Employee.id == employee_id
    ).first()

    if not employee:
        raise HTTPException(
            404,
            "Employee not found"
        )

    if not employee.is_active:
        raise HTTPException(
            400,
            "Employee account is inactive"
        )

    if employee.shift_id is None:
        raise HTTPException(
            400,
            "No shift assigned to this employee"
        )

    shift = db.query(Shift).filter(
        Shift.id == employee.shift_id
    ).first()

    if not shift or not shift.is_active:
        raise HTTPException(
            400,
            "Assigned shift is unavailable or inactive"
        )

    today = date.today()

    existing = db.query(Attendance).filter(
        Attendance.employee_id == employee_id,
        Attendance.attendance_date == today
    ).first()

    if existing:
        raise HTTPException(
            400,
            "Attendance already marked today"
        )

    current_datetime = datetime.now().replace(
        microsecond=0
    )

    allowed_check_in_time = (
        datetime.combine(today, shift.start_time)
        + timedelta(
            minutes=shift.grace_period_minutes
        )
    )

    status = (
        "Late"
        if current_datetime > allowed_check_in_time
        else "Present"
    )

    attendance = Attendance(
        employee_id=employee_id,
        attendance_date=today,
        check_in=current_datetime.time(),
        status=status,
        total_hours=0.0
    )

    db.add(attendance)
    db.commit()
    db.refresh(attendance)

    return attendance


# ==========================================
# START BREAK API
# ==========================================

@app.post(
    "/attendance/break/start/{employee_id}",
    response_model=BreakResponse
)
def start_break(
    employee_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    verify_employee_access(
        employee_id,
        current_user
    )

    today = date.today()

    attendance = db.query(Attendance).filter(
        Attendance.employee_id == employee_id,
        Attendance.attendance_date == today
    ).first()

    if not attendance:
        raise HTTPException(
            404,
            "Attendance record not found"
        )

    if not attendance.check_in:
        raise HTTPException(
            400,
            "Employee has not checked in"
        )

    if attendance.check_out:
        raise HTTPException(
            400,
            "Employee already checked out"
        )

    active_break = db.query(AttendanceBreak).filter(
        AttendanceBreak.attendance_id == attendance.id,
        AttendanceBreak.break_end.is_(None)
    ).first()

    if active_break:
        raise HTTPException(
            400,
            "An active break already exists"
        )

    current_datetime = datetime.now().replace(
        microsecond=0
    )

    new_break = AttendanceBreak(
        attendance_id=attendance.id,
        break_start=current_datetime,
        break_end=None,
        duration_minutes=0.0
    )

    db.add(new_break)
    db.commit()
    db.refresh(new_break)

    return new_break
# ==========================================
# END BREAK API
# ==========================================

@app.post(
    "/attendance/break/end/{employee_id}",
    response_model=BreakResponse
)
def end_break(
    employee_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    verify_employee_access(
        employee_id,
        current_user
    )

    today = date.today()

    attendance = db.query(Attendance).filter(
        Attendance.employee_id == employee_id,
        Attendance.attendance_date == today
    ).first()

    if not attendance:
        raise HTTPException(
            404,
            "Attendance record not found"
        )

    if attendance.check_out:
        raise HTTPException(
            400,
            "Employee already checked out"
        )

    active_break = db.query(AttendanceBreak).filter(
        AttendanceBreak.attendance_id == attendance.id,
        AttendanceBreak.break_end.is_(None)
    ).order_by(
        AttendanceBreak.break_start.desc()
    ).first()

    if not active_break:
        raise HTTPException(
            400,
            "No active break found"
        )

    current_datetime = datetime.now().replace(
        microsecond=0
    )

    if current_datetime <= active_break.break_start:
        raise HTTPException(
            400,
            "Invalid break end time"
        )

    duration_seconds = (
        current_datetime - active_break.break_start
    ).total_seconds()

    active_break.break_end = current_datetime

    active_break.duration_minutes = round(
        duration_seconds / 60,
        2
    )

    db.commit()
    db.refresh(active_break)

    return active_break


# ==========================================
# ATTENDANCE CHECK-OUT
# ==========================================

@app.post(
    "/attendance/check-out/{employee_id}",
    response_model=AttendanceResponse
)
def employee_check_out(
    employee_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    verify_employee_access(
        employee_id,
        current_user
    )

    employee = db.query(Employee).filter(
        Employee.id == employee_id
    ).first()

    if not employee:
        raise HTTPException(
            404,
            "Employee not found"
        )

    today = date.today()

    attendance = db.query(Attendance).filter(
        Attendance.employee_id == employee_id,
        Attendance.attendance_date == today
    ).first()

    if not attendance or not attendance.check_in:
        raise HTTPException(
            404,
            "Check-in record not found"
        )

    if attendance.check_out:
        raise HTTPException(
            400,
            "Employee already checked out"
        )

    active_break = db.query(AttendanceBreak).filter(
        AttendanceBreak.attendance_id == attendance.id,
        AttendanceBreak.break_end.is_(None)
    ).first()

    if active_break:
        raise HTTPException(
            400,
            "Please end your active break before checking out"
        )

    current_time = datetime.now().time().replace(
        microsecond=0
    )

    check_in_datetime = datetime.combine(
        today,
        attendance.check_in
    )

    check_out_datetime = datetime.combine(
        today,
        current_time
    )

    if check_out_datetime <= check_in_datetime:
        raise HTTPException(
            400,
            "Check-out must be after check-in"
        )

    total_seconds = (
        check_out_datetime - check_in_datetime
    ).total_seconds()

    break_records = db.query(
        AttendanceBreak.duration_minutes
    ).filter(
        AttendanceBreak.attendance_id == attendance.id
    ).all()

    total_break_minutes = sum(
        item[0] or 0
        for item in break_records
    )

    net_seconds = (
        total_seconds - (total_break_minutes * 60)
    )

    if net_seconds < 0:
        raise HTTPException(
            400,
            "Break duration exceeds attendance duration"
        )

    attendance.check_out = current_time

    attendance.total_hours = round(
        net_seconds / 3600,
        2
    )

    db.commit()
    db.refresh(attendance)

    return attendance


# ==========================================
# ATTENDANCE BREAK HISTORY
# ==========================================

@app.get(
    "/attendance/breaks/{employee_id}",
    response_model=list[BreakResponse]
)
def get_employee_breaks(
    employee_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    verify_employee_access(
        employee_id,
        current_user
    )

    attendance_records = db.query(Attendance).filter(
        Attendance.employee_id == employee_id
    ).all()

    attendance_ids = [
        attendance.id
        for attendance in attendance_records
    ]

    if not attendance_ids:
        return []

    return db.query(AttendanceBreak).filter(
        AttendanceBreak.attendance_id.in_(
            attendance_ids
        )
    ).order_by(
        AttendanceBreak.break_start.desc()
    ).all()


# ==========================================
# ATTENDANCE HISTORY API
# ==========================================

@app.get(
    "/attendance/employee/{employee_id}",
    response_model=list[AttendanceResponse]
)
def get_employee_attendance_history(
    employee_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    verify_employee_access(
        employee_id,
        current_user
    )

    employee = db.query(Employee).filter(
        Employee.id == employee_id
    ).first()

    if not employee:
        raise HTTPException(
            404,
            "Employee not found"
        )

    return db.query(Attendance).filter(
        Attendance.employee_id == employee_id
    ).order_by(
        Attendance.attendance_date.desc()
    ).all()


# ==========================================
# APPLY LEAVE API
# ==========================================

@app.post(
    "/leaves",
    response_model=LeaveResponse
)
def apply_leave(
    leave: LeaveCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    verify_employee_access(
        leave.employee_id,
        current_user
    )

    employee = db.query(Employee).filter(
        Employee.id == leave.employee_id
    ).first()

    if not employee:
        raise HTTPException(
            404,
            "Employee not found"
        )

    if not employee.is_active:
        raise HTTPException(
            400,
            "Employee account is inactive"
        )

    if leave.end_date < leave.start_date:
        raise HTTPException(
            400,
            "End date cannot be before start date"
        )

    allowed_types = [
        "Casual",
        "Sick",
        "Annual"
    ]

    if leave.leave_type not in allowed_types:
        raise HTTPException(
            400,
            "Invalid leave type"
        )

    new_leave = Leave(
        **leave.model_dump(),
        status="Pending"
    )

    db.add(new_leave)
    db.commit()
    db.refresh(new_leave)

    return new_leave


# ==========================================
# EMPLOYEE LEAVE HISTORY
# ==========================================

@app.get(
    "/leaves/employee/{employee_id}",
    response_model=list[LeaveResponse]
)
def get_employee_leaves(
    employee_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    verify_employee_access(
        employee_id,
        current_user
    )

    employee = db.query(Employee).filter(
        Employee.id == employee_id
    ).first()

    if not employee:
        raise HTTPException(
            404,
            "Employee not found"
        )

    return db.query(Leave).filter(
        Leave.employee_id == employee_id
    ).order_by(
        Leave.applied_on.desc()
    ).all()


# ==========================================
# ADMIN LEAVE APPROVAL
# ==========================================

@app.put(
    "/leaves/{leave_id}/status",
    response_model=LeaveResponse
)
def update_leave_status(
    leave_id: int,
    status: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    leave = db.query(Leave).filter(
        Leave.id == leave_id
    ).first()

    if not leave:
        raise HTTPException(
            404,
            "Leave application not found"
        )

    if status not in [
        "Approved",
        "Rejected"
    ]:
        raise HTTPException(
            400,
            "Status must be Approved or Rejected"
        )

    if leave.status != "Pending":
        raise HTTPException(
            400,
            "Leave application already processed"
        )

    leave.status = status

    db.commit()
    db.refresh(leave)

    return leave
# ==========================================
# SHIFT MANAGEMENT - ADMIN ONLY
# ==========================================

@app.post(
    "/shifts",
    response_model=ShiftResponse
)
def create_shift(
    shift: ShiftCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    existing = db.query(Shift).filter(
        Shift.shift_name == shift.shift_name
    ).first()

    if existing:
        raise HTTPException(
            400,
            "Shift already exists"
        )

    if shift.start_time == shift.end_time:
        raise HTTPException(
            400,
            "Start time and end time cannot be the same"
        )

    if shift.grace_period_minutes < 0:
        raise HTTPException(
            400,
            "Grace period cannot be negative"
        )

    new_shift = Shift(
        **shift.model_dump()
    )

    db.add(new_shift)
    db.commit()
    db.refresh(new_shift)

    return new_shift


# ==========================================
# VIEW SHIFTS - AUTHENTICATED USERS
# ==========================================

@app.get(
    "/shifts",
    response_model=list[ShiftResponse]
)
def get_shifts(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return db.query(Shift).all()


@app.get(
    "/shifts/{shift_id}",
    response_model=ShiftResponse
)
def get_shift(
    shift_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    shift = db.query(Shift).filter(
        Shift.id == shift_id
    ).first()

    if not shift:
        raise HTTPException(
            404,
            "Shift not found"
        )

    return shift


# ==========================================
# EMPLOYEE SHIFT ASSIGNMENT - ADMIN ONLY
# ==========================================

@app.put(
    "/employees/{employee_id}/assign-shift"
)
def assign_employee_shift(
    employee_id: int,
    shift_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    employee = db.query(Employee).filter(
        Employee.id == employee_id
    ).first()

    if not employee:
        raise HTTPException(
            404,
            "Employee not found"
        )

    shift = db.query(Shift).filter(
        Shift.id == shift_id
    ).first()

    if not shift:
        raise HTTPException(
            404,
            "Shift not found"
        )

    if not shift.is_active:
        raise HTTPException(
            400,
            "Shift is inactive"
        )

    employee.shift_id = shift_id

    db.commit()
    db.refresh(employee)

    return {
        "message": "Shift assigned successfully",
        "employee_id": employee.id,
        "employee_name": employee.full_name,
        "shift_id": shift.id,
        "shift_name": shift.shift_name
    }


# ==========================================
# JWT AUTHENTICATION TEST
# ==========================================

@app.get("/auth/me")
def get_my_profile(
    current_user: User = Depends(get_current_user)
):
    return {
        "message": "Authentication successful",
        "user_id": current_user.id,
        "employee_id": current_user.employee_id,
        "username": current_user.username,
        "role": current_user.role
    }


# ==========================================
# ADMIN ROLE TEST
# ==========================================

@app.get("/admin/test")
def admin_test(
    current_user: User = Depends(require_admin)
):
    return {
        "message": "Welcome Admin",
        "username": current_user.username
    }