
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.core.dependencies import require_admin

from app.services import dashboard as dashboard_service


router = APIRouter(
    prefix="/api/dashboard",
    tags=["Dashboard"],
    dependencies=[Depends(require_admin)]
)


# 1. DASHBOARD SUMMARY
@router.get("/summary")
def dashboard_summary(
    db: Session = Depends(get_db)
):
    return dashboard_service.get_dashboard_summary(db)


# 2. TODAY'S ATTENDANCE
@router.get("/attendance/today")
def today_attendance(
    db: Session = Depends(get_db)
):
    return dashboard_service.get_today_attendance(db)


# 3. DEPARTMENT SUMMARY
@router.get("/departments")
def department_summary(
    db: Session = Depends(get_db)
):
    return dashboard_service.get_department_summary(db)


# 4. LEAVE SUMMARY
@router.get("/leaves")
def leave_summary(
    db: Session = Depends(get_db)
):
    return dashboard_service.get_leave_summary(db)


# 5. MONTHLY ATTENDANCE
@router.get("/monthly-attendance")
def monthly_attendance(
    db: Session = Depends(get_db)
):
    return dashboard_service.get_monthly_attendance(db)
