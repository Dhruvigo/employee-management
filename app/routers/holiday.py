from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import inspect as sqlalchemy_inspect
from datetime import date, datetime
from decimal import Decimal

from app.database import get_db
from app.core.dependencies import get_current_user, require_admin

from app.schemas.holiday import (
    HolidayCreate,
    HolidayUpdate,
    HolidayResponse
)

from app.services import holiday as holiday_service
from app.services.audit_log import create_audit_log


router = APIRouter(
    prefix="/api/holidays",
    tags=["Holiday Management"]
)


# Helper: Convert holiday model to audit-log-safe dictionary
def get_holiday_values(holiday):
    if not holiday:
        return None

    values = {}

    for column in sqlalchemy_inspect(holiday).mapper.column_attrs:
        value = getattr(holiday, column.key)

        if isinstance(value, (datetime, date)):
            value = value.isoformat()

        elif isinstance(value, Decimal):
            value = str(value)

        values[column.key] = value

    return values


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
        holiday = holiday_service.create_holiday(db, data)

        create_audit_log(
            db=db,
            entity="Holiday",
            action="CREATE",
            user_id=current_user.id,
            entity_id=holiday.id,
            description=f"Holiday '{holiday.name}' created",
            old_values=None,
            new_values=get_holiday_values(holiday)
        )

        return holiday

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
        raise HTTPException(
            status_code=404,
            detail="Holiday not found"
        )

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
        existing_holiday = holiday_service.get_holiday_by_id(
            db,
            holiday_id
        )

        if not existing_holiday:
            raise HTTPException(
                status_code=404,
                detail="Holiday not found"
            )

        old_values = get_holiday_values(existing_holiday)

        holiday = holiday_service.update_holiday(
            db,
            holiday_id,
            data
        )

        if not holiday:
            raise HTTPException(
                status_code=404,
                detail="Holiday not found"
            )

        create_audit_log(
            db=db,
            entity="Holiday",
            action="UPDATE",
            user_id=current_user.id,
            entity_id=holiday.id,
            description=f"Holiday '{holiday.name}' updated",
            old_values=old_values,
            new_values=get_holiday_values(holiday)
        )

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
    holiday = holiday_service.get_holiday_by_id(
        db,
        holiday_id
    )

    if not holiday:
        raise HTTPException(
            status_code=404,
            detail="Holiday not found"
        )

    old_values = get_holiday_values(holiday)
    holiday_name = holiday.name

    result = holiday_service.delete_holiday(
        db,
        holiday_id
    )

    if not result:
        raise HTTPException(
            status_code=404,
            detail="Holiday not found"
        )

    create_audit_log(
        db=db,
        entity="Holiday",
        action="DELETE",
        user_id=current_user.id,
        entity_id=holiday_id,
        description=f"Holiday '{holiday_name}' deleted",
        old_values=old_values,
        new_values=None
    )

    return {
        "message": "Holiday deleted successfully"
    }
