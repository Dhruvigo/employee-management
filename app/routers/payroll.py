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

from app.schemas.payroll import (
    PayrollCreate,
    PayrollUpdate,
    PayrollStatusUpdate,
    PayrollResponse
)

from app.services.payroll import (
    create_payroll,
    get_all_payrolls,
    get_payroll_by_id,
    update_payroll,
    update_payroll_status,
    mark_payroll_as_paid,
    get_employee_payslips
)


router = APIRouter(
    prefix="/api/payroll",
    tags=["Payroll"]
)


# -----------------------------------------
# EMPLOYEE: GET MY PAID PAYSLIPS
# -----------------------------------------

@router.get(
    "/my-payslips",
    response_model=list[PayrollResponse]
)
def my_payslips(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_employee)
):
    return get_employee_payslips(
        db,
        current_user.employee_id
    )


# -----------------------------------------
# ADMIN: CREATE PAYROLL
# -----------------------------------------

@router.post(
    "/",
    response_model=PayrollResponse,
    status_code=status.HTTP_201_CREATED
)
def create_new_payroll(
    payroll_data: PayrollCreate,
    db: Session = Depends(get_db),
    current_admin: User = Depends(require_admin)
):
    try:
        return create_payroll(db, payroll_data)

    except ValueError as error:
        message = str(error)

        if message == "Employee not found":
            raise HTTPException(
                status_code=404,
                detail=message
            )

        if "already exists" in message:
            raise HTTPException(
                status_code=409,
                detail=message
            )

        raise HTTPException(
            status_code=400,
            detail=message
        )


# -----------------------------------------
# ADMIN: GET ALL PAYROLLS WITH FILTERS
# -----------------------------------------

@router.get(
    "/",
    response_model=list[PayrollResponse]
)
def list_payrolls(
    employee_id: int | None = Query(default=None, gt=0),
    month: int | None = Query(default=None, ge=1, le=12),
    year: int | None = Query(default=None, ge=2000, le=2100),
    status_filter: str | None = Query(
        default=None,
        alias="status",
        pattern="^(pending|approved|rejected|paid)$"
    ),
    db: Session = Depends(get_db),
    current_admin: User = Depends(require_admin)
):
    return get_all_payrolls(
        db=db,
        employee_id=employee_id,
        month=month,
        year=year,
        status=status_filter
    )


# -----------------------------------------
# ADMIN: GET PAYROLL BY ID
# -----------------------------------------

@router.get(
    "/{payroll_id}",
    response_model=PayrollResponse
)
def get_payroll(
    payroll_id: int,
    db: Session = Depends(get_db),
    current_admin: User = Depends(require_admin)
):
    payroll = get_payroll_by_id(db, payroll_id)

    if not payroll:
        raise HTTPException(
            status_code=404,
            detail="Payroll not found"
        )

    return payroll


# -----------------------------------------
# ADMIN: UPDATE PENDING PAYROLL
# -----------------------------------------

@router.put(
    "/{payroll_id}",
    response_model=PayrollResponse
)
def edit_payroll(
    payroll_id: int,
    payroll_data: PayrollUpdate,
    db: Session = Depends(get_db),
    current_admin: User = Depends(require_admin)
):
    try:
        return update_payroll(
            db,
            payroll_id,
            payroll_data
        )

    except ValueError as error:
        message = str(error)

        if message == "Payroll not found":
            raise HTTPException(
                status_code=404,
                detail=message
            )

        raise HTTPException(
            status_code=400,
            detail=message
        )


# -----------------------------------------
# ADMIN: APPROVE OR REJECT PAYROLL
# -----------------------------------------

@router.put(
    "/{payroll_id}/status",
    response_model=PayrollResponse
)
def change_payroll_status(
    payroll_id: int,
    status_data: PayrollStatusUpdate,
    db: Session = Depends(get_db),
    current_admin: User = Depends(require_admin)
):
    try:
        return update_payroll_status(
            db=db,
            payroll_id=payroll_id,
            status=status_data.status,
            admin_id=current_admin.id
        )

    except ValueError as error:
        message = str(error)

        if message == "Payroll not found":
            raise HTTPException(
                status_code=404,
                detail=message
            )

        raise HTTPException(
            status_code=400,
            detail=message
        )


# -----------------------------------------
# ADMIN: MARK PAYROLL AS PAID
# -----------------------------------------

@router.put(
    "/{payroll_id}/pay",
    response_model=PayrollResponse
)
def pay_payroll(
    payroll_id: int,
    db: Session = Depends(get_db),
    current_admin: User = Depends(require_admin)
):
    try:
        return mark_payroll_as_paid(
            db,
            payroll_id
        )

    except ValueError as error:
        message = str(error)

        if message == "Payroll not found":
            raise HTTPException(
                status_code=404,
                detail=message
            )

        raise HTTPException(
            status_code=400,
            detail=message
        )
