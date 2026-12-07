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

from app.services.audit_log import create_audit_log


router = APIRouter(
    prefix="/api/payroll",
    tags=["Payroll"]
)


# -----------------------------------------
# HELPER: GET JSON-SAFE PAYROLL VALUES
# -----------------------------------------

def get_payroll_values(payroll):
    if not payroll:
        return None

    fields = [
        "id",
        "employee_id",
        "month",
        "year",
        "basic_salary",
        "allowances",
        "deductions",
        "gross_salary",
        "net_salary",
        "status",
        "payment_date",
        "paid_at",
    ]

    values = {}

    for field in fields:
        if hasattr(payroll, field):
            value = getattr(payroll, field)

            if value is not None and not isinstance(
                value, (str, int, float, bool)
            ):
                value = str(value)

            values[field] = value

    return values


# -----------------------------------------
# HELPER: CREATE PAYROLL AUDIT LOG
# -----------------------------------------

def log_payroll(
    db: Session,
    current_admin: User,
    action: str,
    payroll,
    description: str,
    old_values=None,
    new_values=None,
):
    create_audit_log(
        db=db,
        user_id=current_admin.id,
        action=action,
        entity="Payroll",
        entity_id=payroll.id,
        description=description,
        old_values=old_values,
        new_values=new_values,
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
        payroll = create_payroll(db, payroll_data)

        log_payroll(
            db=db,
            current_admin=current_admin,
            action="CREATE",
            payroll=payroll,
            description="Payroll created",
            new_values=get_payroll_values(payroll),
        )

        return payroll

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
        existing_payroll = get_payroll_by_id(db, payroll_id)

        if not existing_payroll:
            raise HTTPException(
                status_code=404,
                detail="Payroll not found"
            )

        old_values = get_payroll_values(existing_payroll)

        payroll = update_payroll(
            db,
            payroll_id,
            payroll_data
        )

        log_payroll(
            db=db,
            current_admin=current_admin,
            action="UPDATE",
            payroll=payroll,
            description="Payroll details updated",
            old_values=old_values,
            new_values=get_payroll_values(payroll),
        )

        return payroll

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
        existing_payroll = get_payroll_by_id(db, payroll_id)

        if not existing_payroll:
            raise HTTPException(
                status_code=404,
                detail="Payroll not found"
            )

        old_values = get_payroll_values(existing_payroll)

        payroll = update_payroll_status(
            db=db,
            payroll_id=payroll_id,
            status=status_data.status,
            admin_id=current_admin.id
        )

        log_payroll(
            db=db,
            current_admin=current_admin,
            action="UPDATE",
            payroll=payroll,
            description=f"Payroll status changed to {status_data.status}",
            old_values=old_values,
            new_values=get_payroll_values(payroll),
        )

        return payroll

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
        existing_payroll = get_payroll_by_id(db, payroll_id)

        if not existing_payroll:
            raise HTTPException(
                status_code=404,
                detail="Payroll not found"
            )

        old_values = get_payroll_values(existing_payroll)

        payroll = mark_payroll_as_paid(
            db,
            payroll_id
        )

        log_payroll(
            db=db,
            current_admin=current_admin,
            action="UPDATE",
            payroll=payroll,
            description="Payroll marked as paid",
            old_values=old_values,
            new_values=get_payroll_values(payroll),
        )

        return payroll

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
