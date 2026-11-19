from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.core.dependencies import require_employee

from app.services import employee_dashboard as dashboard_service


router = APIRouter(
    prefix="/api/employee-dashboard",
    tags=["Employee Dashboard"]
)


# 1. EMPLOYEE DASHBOARD SUMMARY
@router.get("/summary")
def employee_dashboard_summary(
    current_user=Depends(require_employee),
    db: Session = Depends(get_db)
):
    try:
        return dashboard_service.get_employee_dashboard_summary(
            db,
            current_user.employee_id
        )

    except ValueError as error:
        raise HTTPException(
            status_code=404,
            detail=str(error)
        )


# 2. EMPLOYEE PROFILE
@router.get("/profile")
def employee_profile(
    current_user=Depends(require_employee),
    db: Session = Depends(get_db)
):
    try:
        return dashboard_service.get_employee_profile(
            db,
            current_user.employee_id
        )

    except ValueError as error:
        raise HTTPException(
            status_code=404,
            detail=str(error)
        )


# 3. EMPLOYEE ATTENDANCE HISTORY
@router.get("/attendance")
def employee_attendance(
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    current_user=Depends(require_employee),
    db: Session = Depends(get_db)
):
    return dashboard_service.get_employee_attendance(
        db,
        current_user.employee_id,
        page,
        limit
    )


# 4. EMPLOYEE LEAVE SUMMARY AND HISTORY
@router.get("/leaves")
def employee_leaves(
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    current_user=Depends(require_employee),
    db: Session = Depends(get_db)
):
    return dashboard_service.get_employee_leaves(
        db,
        current_user.employee_id,
        page,
        limit
    )
