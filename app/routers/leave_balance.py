from datetime import datetime

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    status
)

from sqlalchemy.orm import Session

from app.database import get_db

from app.core.dependencies import (
    require_admin,
    require_employee
)

from app.models.user import User

from app.schemas.leave_balance import (
    LeaveBalanceCreate,
    LeaveBalanceUpdate,
    LeaveBalanceResponse
)

from app.services.leave_balance import (
    create_leave_balance,
    get_all_leave_balances,
    get_employee_leave_balances,
    update_leave_balance
)


router = APIRouter(
    prefix="/api/leave-balances",
    tags=["Leave Balance Management"]
)


# -----------------------------------------
# ADMIN: CREATE LEAVE BALANCE
# -----------------------------------------

@router.post(
    "/",
    response_model=LeaveBalanceResponse,
    status_code=status.HTTP_201_CREATED
)
def create_balance(
    balance_data: LeaveBalanceCreate,
    db: Session = Depends(get_db),
    current_admin: User = Depends(require_admin)
):
    try:
        return create_leave_balance(db, balance_data)

    except ValueError as error:
        message = str(error)

        if message == "Employee not found":
            raise HTTPException(
                status_code=404,
                detail=message
            )

        raise HTTPException(
            status_code=400,
            detail=message
        )


# -----------------------------------------
# ADMIN: GET ALL LEAVE BALANCES
# -----------------------------------------

@router.get(
    "/",
    response_model=list[LeaveBalanceResponse]
)
def list_leave_balances(
    employee_id: int | None = Query(default=None, gt=0),
    leave_type: str | None = None,
    year: int | None = Query(default=None, ge=2000, le=2100),
    db: Session = Depends(get_db),
    current_admin: User = Depends(require_admin)
):
    return get_all_leave_balances(
        db=db,
        employee_id=employee_id,
        leave_type=leave_type,
        year=year
    )


# -----------------------------------------
# EMPLOYEE: GET MY LEAVE BALANCES
# -----------------------------------------

@router.get(
    "/my-balance",
    response_model=list[LeaveBalanceResponse]
)
def my_leave_balance(
    year: int | None = Query(
        default=None,
        ge=2000,
        le=2100
    ),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_employee)
):
    selected_year = year or datetime.now().year

    return get_employee_leave_balances(
        db=db,
        employee_id=current_user.employee_id,
        year=selected_year
    )


# -----------------------------------------
# ADMIN: UPDATE LEAVE ALLOCATION
# -----------------------------------------

@router.put(
    "/{balance_id}",
    response_model=LeaveBalanceResponse
)
def edit_leave_balance(
    balance_id: int,
    balance_data: LeaveBalanceUpdate,
    db: Session = Depends(get_db),
    current_admin: User = Depends(require_admin)
):
    try:
        return update_leave_balance(
            db,
            balance_id,
            balance_data
        )

    except ValueError as error:
        message = str(error)

        if message == "Leave balance not found":
            raise HTTPException(
                status_code=404,
                detail=message
            )

        raise HTTPException(
            status_code=400,
            detail=message
        )
