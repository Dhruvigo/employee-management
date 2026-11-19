
from datetime import datetime
from zoneinfo import ZoneInfo

from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models.employee import Employee
from app.models.department import Department
from app.models.attendance import Attendance
from app.models.leave import Leave


TIMEZONE = ZoneInfo("Asia/Kolkata")


# Get today's date in Indian Standard Time
def get_today():
    return datetime.now(TIMEZONE).date()


# 1. DASHBOARD SUMMARY
def get_dashboard_summary(db: Session):

    today = get_today()

    total_employees = db.query(Employee).count()

    active_employees = db.query(Employee).filter(
        Employee.status == "active"
    ).count()

    total_departments = db.query(Department).count()

    present = db.query(Attendance).filter(
        Attendance.attendance_date == today,
        Attendance.status == "present"
    ).count()

    half_day = db.query(Attendance).filter(
        Attendance.attendance_date == today,
        Attendance.status == "half_day"
    ).count()

    recorded_employees = db.query(
        func.count(func.distinct(Attendance.employee_id))
    ).filter(
        Attendance.attendance_date == today
    ).scalar() or 0

    checked_in = db.query(Attendance).filter(
        Attendance.attendance_date == today,
        Attendance.check_in.isnot(None),
        Attendance.check_out.is_(None)
    ).count()

    absent = max(active_employees - recorded_employees, 0)

    return {
        "total_employees": total_employees,
        "active_employees": active_employees,
        "total_departments": total_departments,
        "present_today": present,
        "half_day_today": half_day,
        "absent_today": absent,
        "currently_checked_in": checked_in
    }


# 2. TODAY'S ATTENDANCE SUMMARY
def get_today_attendance(db: Session):

    today = get_today()

    total_employees = db.query(Employee).filter(
        Employee.status == "active"
    ).count()

    attendance_records = db.query(
        Attendance.status,
        func.count(func.distinct(Attendance.employee_id))
    ).filter(
        Attendance.attendance_date == today
    ).group_by(
        Attendance.status
    ).all()

    summary = {
        "present": 0,
        "half_day": 0,
        "absent": 0
    }

    for status, count in attendance_records:
        if status in summary and status != "absent":
            summary[status] = count

    recorded_employees = db.query(
        func.count(func.distinct(Attendance.employee_id))
    ).filter(
        Attendance.attendance_date == today
    ).scalar() or 0

    summary["absent"] = max(
        total_employees - recorded_employees, 0
    )

    return {
        "date": today,
        "total_employees": total_employees,
        "present": summary["present"],
        "half_day": summary["half_day"],
        "absent": summary["absent"]
    }


# 3. DEPARTMENT-WISE EMPLOYEE SUMMARY
def get_department_summary(db: Session):

    departments = db.query(
        Department.id,
        Department.name,
        func.count(Employee.id).label("employee_count")
    ).outerjoin(
        Employee,
        Employee.department_id == Department.id
    ).group_by(
        Department.id,
        Department.name
    ).order_by(
        Department.name
    ).all()

    return [
        {
            "department_id": department.id,
            "department_name": department.name,
            "employee_count": department.employee_count
        }
        for department in departments
    ]


# 4. LEAVE SUMMARY
def get_leave_summary(db: Session):

    leave_records = db.query(
        Leave.status,
        func.count(Leave.id)
    ).group_by(
        Leave.status
    ).all()

    summary = {
        "pending": 0,
        "approved": 0,
        "rejected": 0
    }

    for status, count in leave_records:
        if status in summary:
            summary[status] = count

    return {
        "pending": summary["pending"],
        "approved": summary["approved"],
        "rejected": summary["rejected"]
    }


# 5. MONTHLY ATTENDANCE SUMMARY
def get_monthly_attendance(db: Session):

    today = get_today()

    attendance_records = db.query(
        Attendance.status,
        func.count(Attendance.id)
    ).filter(
        func.extract("month", Attendance.attendance_date) == today.month,
        func.extract("year", Attendance.attendance_date) == today.year
    ).group_by(
        Attendance.status
    ).all()

    summary = {
        "present": 0,
        "half_day": 0,
        "absent": 0
    }

    for status, count in attendance_records:
        if status in summary:
            summary[status] = count

    return {
        "month": today.month,
        "year": today.year,
        "attendance": summary
    }
