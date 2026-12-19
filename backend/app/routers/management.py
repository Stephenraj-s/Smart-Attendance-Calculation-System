
from datetime import date
from calendar import monthrange

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from backend.app.core.dependencies import get_db, get_current_user, require_admin
from backend.app.models.employee import Employee
from backend.app.models.attendance import Attendance
from backend.app.models.leave import Leave
from backend.app.models.user import User

router = APIRouter(tags=["Management Reports"])


# ADMIN: VIEW ALL LEAVE REQUESTS
@router.get("/admin/leaves")
def get_all_leaves(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    records = (
        db.query(Leave, Employee)
        .join(Employee, Leave.employee_id == Employee.id)
        .order_by(Leave.applied_on.desc())
        .all()
    )

    return [
        {
            "id": leave.id,
            "employee_id": leave.employee_id,
            "employee_name": employee.full_name,
            "employee_code": employee.employee_code,
            "department": employee.department,
            "leave_type": leave.leave_type,
            "start_date": leave.start_date,
            "end_date": leave.end_date,
            "reason": leave.reason,
            "status": leave.status,
            "applied_on": leave.applied_on
        }
        for leave, employee in records
    ]


# ADMIN: DASHBOARD SUMMARY
@router.get("/reports/summary")
def get_report_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    today = date.today()

    total_employees = db.query(Employee).filter(
        Employee.is_active == True
    ).count()

    records = db.query(Attendance).filter(
        Attendance.attendance_date == today
    ).all()

    attended_ids = {record.employee_id for record in records}

    present = sum(
        1 for record in records
        if record.status in ["Present", "Late"]
    )

    late = sum(
        1 for record in records
        if record.status == "Late"
    )

    pending_leaves = db.query(Leave).filter(
        Leave.status == "Pending"
    ).count()

    total_hours = sum(record.total_hours or 0 for record in records)

    return {
        "date": today,
        "total_employees": total_employees,
        "present": present,
        "absent": max(total_employees - len(attended_ids), 0),
        "late": late,
        "pending_leaves": pending_leaves,
        "total_hours": round(total_hours, 2)
    }


# ADMIN: MONTHLY ATTENDANCE REPORT
@router.get("/reports/monthly")
def get_monthly_report(
    year: int = Query(default=None),
    month: int = Query(default=None, ge=1, le=12),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    today = date.today()
    year = year or today.year
    month = month or today.month

    if year < 2000 or year > 2100:
        raise HTTPException(status_code=400, detail="Invalid year")

    total_days = monthrange(year, month)[1]
    active_count = db.query(Employee).filter(
        Employee.is_active == True
    ).count()

    records = db.query(Attendance).filter(
        Attendance.attendance_date >= date(year, month, 1),
        Attendance.attendance_date <= date(year, month, total_days)
    ).all()

    daily_data = []

    for day in range(1, total_days + 1):
        current_date = date(year, month, day)

        day_records = [
            record for record in records
            if record.attendance_date == current_date
        ]

        attended_ids = {record.employee_id for record in day_records}

        present = sum(
            1 for record in day_records
            if record.status in ["Present", "Late"]
        )

        late = sum(
            1 for record in day_records
            if record.status == "Late"
        )

        daily_data.append({
            "date": current_date,
            "present": present,
            "absent": max(active_count - len(attended_ids), 0),
            "late": late,
            "total_hours": round(
                sum(record.total_hours or 0 for record in day_records), 2
            )
        })

    return {
        "year": year,
        "month": month,
        "total_employees": active_count,
        "daily_data": daily_data
    }


# ADMIN: DEPARTMENT REPORT
@router.get("/reports/departments")
def get_department_report(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    today = date.today()

    employees = db.query(Employee).filter(
        Employee.is_active == True
    ).all()

    attendance_records = db.query(Attendance).filter(
        Attendance.attendance_date == today
    ).all()

    departments = {}

    for employee in employees:
        department = employee.department

        if department not in departments:
            departments[department] = {
                "department": department,
                "total_employees": 0,
                "present": 0,
                "late": 0,
                "absent": 0
            }

        departments[department]["total_employees"] += 1

    for record in attendance_records:
        employee = next(
            (e for e in employees if e.id == record.employee_id),
            None
        )

        if employee is None:
            continue

        department = departments[employee.department]

        if record.status in ["Present", "Late"]:
            department["present"] += 1

        if record.status == "Late":
            department["late"] += 1

    for department in departments.values():
        department["absent"] = max(
            department["total_employees"] - department["present"], 0
        )
    
    return list(departments.values())
