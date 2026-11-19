
from datetime import datetime
from zoneinfo import ZoneInfo

from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models.employee import Employee
from app.models.attendance import Attendance
from app.models.leave import Leave


TIMEZONE = ZoneInfo("Asia/Kolkata")


def get_today():
    return datetime.now(TIMEZONE).date()


# 1. EMPLOYEE DASHBOARD SUMMARY
def get_employee_dashboard_summary(
    db: Session,
    employee_id: int
):

    today = get_today()

    employee = db.query(Employee).filter(
        Employee.id == employee_id
    ).first()

    if not employee:
        raise ValueError("Employee not found")

    # Today's attendance
    today_attendance = db.query(Attendance).filter(
        Attendance.employee_id == employee_id,
        Attendance.attendance_date == today
    ).first()

    # Total attendance records
    total_attendance = db.query(Attendance).filter(
        Attendance.employee_id == employee_id
    ).count()

    # Present days
    present_days = db.query(Attendance).filter(
        Attendance.employee_id == employee_id,
        Attendance.status == "present"
    ).count()

    # Half days
    half_days = db.query(Attendance).filter(
        Attendance.employee_id == employee_id,
        Attendance.status == "half_day"
    ).count()

    # Leave counts
    pending_leaves = db.query(Leave).filter(
        Leave.employee_id == employee_id,
        Leave.status == "pending"
    ).count()

    approved_leaves = db.query(Leave).filter(
        Leave.employee_id == employee_id,
        Leave.status == "approved"
    ).count()

    rejected_leaves = db.query(Leave).filter(
        Leave.employee_id == employee_id,
        Leave.status == "rejected"
    ).count()

    return {
        "employee_id": employee.id,
        "employee_name": (
            f"{employee.first_name} {employee.last_name}"
        ),
        "today": today,
        "today_attendance": (
            today_attendance.status if today_attendance else "not_checked_in"
        ),
        "check_in": (
            today_attendance.check_in if today_attendance else None
        ),
        "check_out": (
            today_attendance.check_out if today_attendance else None
        ),
        "total_attendance": total_attendance,
        "present_days": present_days,
        "half_days": half_days,
        "pending_leaves": pending_leaves,
        "approved_leaves": approved_leaves,
        "rejected_leaves": rejected_leaves
    }


# 2. EMPLOYEE PROFILE
def get_employee_profile(
    db: Session,
    employee_id: int
):

    employee = db.query(Employee).filter(
        Employee.id == employee_id
    ).first()

    if not employee:
        raise ValueError("Employee not found")

    return employee


# 3. EMPLOYEE ATTENDANCE HISTORY
def get_employee_attendance(
    db: Session,
    employee_id: int,
    page: int = 1,
    limit: int = 10
):

    query = db.query(Attendance).filter(
        Attendance.employee_id == employee_id
    )

    total = query.count()

    records = query.order_by(
        Attendance.attendance_date.desc()
    ).offset(
        (page - 1) * limit
    ).limit(limit).all()

    return {
        "total": total,
        "page": page,
        "limit": limit,
        "attendance": records
    }


# 4. EMPLOYEE LEAVE SUMMARY AND HISTORY
def get_employee_leaves(
    db: Session,
    employee_id: int,
    page: int = 1,
    limit: int = 10
):

    query = db.query(Leave).filter(
        Leave.employee_id == employee_id
    )

    total = query.count()

    pending = query.filter(
        Leave.status == "pending"
    ).count()

    approved = query.filter(
        Leave.status == "approved"
    ).count()

    rejected = query.filter(
        Leave.status == "rejected"
    ).count()

    records = query.order_by(
        Leave.created_at.desc()
    ).offset(
        (page - 1) * limit
    ).limit(limit).all()

    return {
        "total": total,
        "pending": pending,
        "approved": approved,
        "rejected": rejected,
        "page": page,
        "limit": limit,
        "leaves": records
    }
