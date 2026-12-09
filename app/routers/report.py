from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.routers.auth import get_current_user

from app.schemas.report import (
    ReportCreate,
    ReportResponse,
)

from app.services import report as report_service


router = APIRouter(
    prefix="/api/reports",
    tags=["Reports"]
)


# HELPER: CHECK ADMIN ACCESS
def check_admin(current_user):
    if current_user.role.lower() != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )


# 1. CREATE REPORT
@router.post(
    "/",
    response_model=ReportResponse,
    status_code=status.HTTP_201_CREATED
)
def create_report(
    report_data: ReportCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    check_admin(current_user)

    try:
        new_report = report_service.create_report(
            db=db,
            report_data=report_data,
            generated_by=current_user.id,
        )

        return new_report

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


# 2. GET ALL REPORTS
@router.get(
    "/",
    response_model=list[ReportResponse]
)
def get_all_reports(
    report_type: str | None = Query(None),
    report_status: str | None = Query(None, alias="status"),
    generated_by: int | None = Query(None),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    check_admin(current_user)

    return report_service.get_all_reports(
        db=db,
        generated_by=generated_by,
        report_type=report_type,
        status=report_status,
    )


# 3. GET REPORT BY ID
@router.get(
    "/{report_id}",
    response_model=ReportResponse
)
def get_report_by_id(
    report_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    check_admin(current_user)

    report = report_service.get_report_by_id(
        db=db,
        report_id=report_id,
    )

    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Report not found"
        )

    return report


# 4. UPDATE REPORT
@router.patch(
    "/{report_id}",
    response_model=ReportResponse
)
def update_report(
    report_id: int,
    file_path: str | None = Query(None),
    report_status: str | None = Query(
        None,
        alias="status"
    ),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    check_admin(current_user)

    try:
        updated_report = report_service.update_report(
            db=db,
            report_id=report_id,
            file_path=file_path,
            status=report_status,
        )

        if not updated_report:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Report not found"
            )

        return updated_report

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


# 5. DELETE REPORT
@router.delete(
    "/{report_id}",
    status_code=status.HTTP_200_OK
)
def delete_report(
    report_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    check_admin(current_user)

    try:
        deleted = report_service.delete_report(
            db=db,
            report_id=report_id,
        )

        if not deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Report not found"
            )

        return {
            "message": "Report deleted successfully"
        }

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )