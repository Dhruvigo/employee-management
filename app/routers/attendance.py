from datetime import date, datetime
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.core.dependencies import require_admin, require_employee
from app.schemas.attendance import AttendanceCreate, AttendanceResponse
from app.services import attendance as attendance_service
from app.services.audit_log import create_audit_log


TIMEZONE = ZoneInfo("Asia/Kolkata")

router = APIRouter(
    prefix="/api/attendance",
    tags=["Attendance"],
)


# Helper: convert attendance fields into JSON-safe values
def get_attendance_values(attendance):
    if not attendance:
        return None

    fields = [
        "id",
        "employee_id",
        "attendance_date",
        "check_in",
        "check_out",
        "total_hours",
        "status",
    ]

    values = {}

    for field in fields:
        value = getattr(attendance, field, None)

        if value is not None and not isinstance(
            value, (str, int, float, bool)
        ):
            value = str(value)

        values[field] = value

    return values


# Helper: create attendance audit log
def log_attendance(
    db: Session,
    current_user,
    action: str,
    attendance,
    description: str,
    old_values=None,
    new_values=None,
):
    create_audit_log(
        db=db,
        user_id=getattr(current_user, "id", None),
        action=action,
        entity="Attendance",
        entity_id=getattr(attendance, "id", None),
        description=description,
        old_values=old_values,
        new_values=new_values,
    )


# 1. ADMIN CHECK IN
@router.post(
    "/check-in",
    response_model=AttendanceResponse,
)
def check_in(
    data: AttendanceCreate,
    current_user=Depends(require_admin),
    db: Session = Depends(get_db),
):
    try:
        attendance = attendance_service.check_in(
            db,
            data.employee_id,
        )

        log_attendance(
            db=db,
            current_user=current_user,
            action="CREATE",
            attendance=attendance,
            description="Employee attendance check-in recorded",
            new_values=get_attendance_values(attendance),
        )

        return attendance

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        )


# 2. ADMIN CHECK OUT
@router.post(
    "/check-out",
    response_model=AttendanceResponse,
)
def check_out(
    data: AttendanceCreate,
    current_user=Depends(require_admin),
    db: Session = Depends(get_db),
):
    try:
        today = datetime.now(TIMEZONE).date()

        previous_records = attendance_service.get_attendance_records(
            db,
            employee_id=data.employee_id,
            attendance_date=today,
        )

        old_values = (
            get_attendance_values(previous_records[0])
            if previous_records
            else None
        )

        attendance = attendance_service.check_out(
            db,
            data.employee_id,
        )

        log_attendance(
            db=db,
            current_user=current_user,
            action="UPDATE",
            attendance=attendance,
            description="Employee attendance check-out recorded",
            old_values=old_values,
            new_values=get_attendance_values(attendance),
        )

        return attendance

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        )


# 3. ADMIN ATTENDANCE RECORDS
@router.get(
    "/",
    response_model=list[AttendanceResponse],
)
def get_attendance(
    employee_id: int = Query(None, ge=1),
    attendance_date: date = Query(None),
    current_user=Depends(require_admin),
    db: Session = Depends(get_db),
):
    return attendance_service.get_attendance_records(
        db,
        employee_id=employee_id,
        attendance_date=attendance_date,
    )


# 4. ADMIN MONTHLY REPORT
@router.get(
    "/monthly-report",
)
def monthly_report(
    year: int = Query(..., ge=2000),
    month: int = Query(..., ge=1, le=12),
    employee_id: int = Query(None, ge=1),
    current_user=Depends(require_admin),
    db: Session = Depends(get_db),
):
    try:
        return attendance_service.get_monthly_report(
            db=db,
            year=year,
            month=month,
            employee_id=employee_id,
        )

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        )


# 5. EMPLOYEE SELF CHECK IN
@router.post(
    "/my-check-in",
    response_model=AttendanceResponse,
)
def my_check_in(
    current_user=Depends(require_employee),
    db: Session = Depends(get_db),
):
    try:
        attendance = attendance_service.check_in(
            db,
            current_user.employee_id,
        )

        log_attendance(
            db=db,
            current_user=current_user,
            action="CREATE",
            attendance=attendance,
            description="Employee self check-in recorded",
            new_values=get_attendance_values(attendance),
        )

        return attendance

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        )


# 6. EMPLOYEE SELF CHECK OUT
@router.post(
    "/my-check-out",
    response_model=AttendanceResponse,
)
def my_check_out(
    current_user=Depends(require_employee),
    db: Session = Depends(get_db),
):
    try:
        today = datetime.now(TIMEZONE).date()

        previous_records = attendance_service.get_attendance_records(
            db,
            employee_id=current_user.employee_id,
            attendance_date=today,
        )

        old_values = (
            get_attendance_values(previous_records[0])
            if previous_records
            else None
        )

        attendance = attendance_service.check_out(
            db,
            current_user.employee_id,
        )

        log_attendance(
            db=db,
            current_user=current_user,
            action="UPDATE",
            attendance=attendance,
            description="Employee self check-out recorded",
            old_values=old_values,
            new_values=get_attendance_values(attendance),
        )

        return attendance

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        )


# 7. EMPLOYEE OWN ATTENDANCE RECORDS
@router.get(
    "/my-records",
    response_model=list[AttendanceResponse],
)
def my_attendance_records(
    current_user=Depends(require_employee),
    db: Session = Depends(get_db),
):
    return attendance_service.get_attendance_records(
        db,
        employee_id=current_user.employee_id,
    )


# 8. EMPLOYEE MY MONTHLY ATTENDANCE REPORT
@router.get(
    "/my-monthly-report",
)
def my_monthly_report(
    year: int = Query(..., ge=2000),
    month: int = Query(..., ge=1, le=12),
    current_user=Depends(require_employee),
    db: Session = Depends(get_db),
):
    try:
        report = attendance_service.get_monthly_report(
            db=db,
            year=year,
            month=month,
            employee_id=current_user.employee_id,
        )

        if not report:
            return {
                "message": "No attendance records found for this month",
                "year": year,
                "month": month,
                "employee_id": current_user.employee_id,
                "report": None,
            }

        return report[0]

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        )
