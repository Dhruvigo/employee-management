from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.core.dependencies import require_admin, require_employee

from app.schemas.holiday import (
    HolidayCreate,
    HolidayUpdate,
    HolidayResponse
)
from app.core.dependencies import get_current_user, require_admin
from app.services import holiday as holiday_service


router = APIRouter(
    prefix="/api/holidays",
    tags=["Holiday Management"]
)


# 1. ADMIN: CREATE HOLIDAY
@router.post(
    "/",
    response_model=HolidayResponse,
    status_code=201
)
def create_holiday(
    data: HolidayCreate,
    db: Session = Depends(get_db),
    current_user=Depends(require_admin)
):
    try:
        return holiday_service.create_holiday(db, data)

    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))


# 2. ADMIN AND EMPLOYEE: GET ALL HOLIDAYS
@router.get(
    "/",
    response_model=list[HolidayResponse]
)
def get_holidays(
    year: int | None = Query(default=None, ge=2000, le=2100),
    holiday_type: str | None = None,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    if current_user.role not in ["admin", "employee"]:
        raise HTTPException(
            status_code=403,
            detail="Access forbidden"
        )

    return holiday_service.get_holidays(
        db,
        year=year,
        holiday_type=holiday_type,
        is_active=True
    )

# 3. ADMIN: GET HOLIDAY BY ID
@router.get(
    "/{holiday_id}",
    response_model=HolidayResponse
)
def get_holiday(
    holiday_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(require_admin)
):
    holiday = holiday_service.get_holiday_by_id(db, holiday_id)

    if not holiday:
        raise HTTPException(status_code=404, detail="Holiday not found")

    return holiday


# 4. ADMIN: UPDATE HOLIDAY
@router.put(
    "/{holiday_id}",
    response_model=HolidayResponse
)
def update_holiday(
    holiday_id: int,
    data: HolidayUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(require_admin)
):
    try:
        holiday = holiday_service.update_holiday(db, holiday_id, data)

        if not holiday:
            raise HTTPException(status_code=404, detail="Holiday not found")

        return holiday

    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))


# 5. ADMIN: DELETE HOLIDAY
@router.delete("/{holiday_id}")
def delete_holiday(
    holiday_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(require_admin)
):
    result = holiday_service.delete_holiday(db, holiday_id)

    if not result:
        raise HTTPException(status_code=404, detail="Holiday not found")

    return {"message": "Holiday deleted successfully"}
