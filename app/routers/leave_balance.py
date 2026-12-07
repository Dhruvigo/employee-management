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

from app.services.audit_log import create_audit_log


router = APIRouter(
    prefix="/api/leave-balances",
    tags=["Leave Balance Management"]
)


# -----------------------------------------
# HELPER: GET JSON-SAFE LEAVE BALANCE VALUES
# -----------------------------------------

def get_leave_balance_values(balance):
    if not balance:
        return None

    fields = [
        "id",
        "employee_id",
        "leave_type",
        "year",
        "total_leaves",
        "allocated_leaves",
        "used_leaves",
        "remaining_leaves",
        "balance",
    ]

    values = {}

    for field in fields:
        if hasattr(balance, field):
            value = getattr(balance, field)

            if value is not None and not isinstance(
                value, (str, int, float, bool)
            ):
                value = str(value)

            values[field] = value

    return values


# -----------------------------------------
# HELPER: FIND LEAVE BALANCE BY ID
# -----------------------------------------

def get_leave_balance_by_id(db: Session, balance_id: int):
    balances = get_all_leave_balances(db=db)

    for balance in balances:
        if balance.id == balance_id:
            return balance

    return None


# -----------------------------------------
# HELPER: CREATE AUDIT LOG
# -----------------------------------------

def log_leave_balance(
    db: Session,
    current_admin: User,
    action: str,
    balance,
    description: str,
    old_values=None,
    new_values=None,
):
    create_audit_log(
        db=db,
        user_id=current_admin.id,
        action=action,
        entity="LeaveBalance",
        entity_id=balance.id,
        description=description,
        old_values=old_values,
        new_values=new_values,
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
        balance = create_leave_balance(db, balance_data)

        log_leave_balance(
            db=db,
            current_admin=current_admin,
            action="CREATE",
            balance=balance,
            description="Leave balance created",
            new_values=get_leave_balance_values(balance),
        )

        return balance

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
        existing_balance = get_leave_balance_by_id(
            db,
            balance_id
        )

        if not existing_balance:
            raise HTTPException(
                status_code=404,
                detail="Leave balance not found"
            )

        old_values = get_leave_balance_values(existing_balance)

        balance = update_leave_balance(
            db,
            balance_id,
            balance_data
        )

        log_leave_balance(
            db=db,
            current_admin=current_admin,
            action="UPDATE",
            balance=balance,
            description="Leave allocation updated",
            old_values=old_values,
            new_values=get_leave_balance_values(balance),
        )

        return balance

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
