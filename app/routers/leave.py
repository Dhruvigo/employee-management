from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.core.dependencies import require_admin, require_employee

from app.schemas.leave import (
    LeaveCreate,
    LeaveStatusUpdate,
    LeaveResponse,
)

from app.schemas.notification import NotificationCreate

from app.services import leave as leave_service
from app.services import notification as notification_service
from app.services.audit_log import create_audit_log

from app.models.user import User


router = APIRouter(
    prefix="/api/leaves",
    tags=["Leave Management"]
)


# --------------------------------------------------
# HELPER: CONVERT LEAVE DATA INTO JSON-SAFE VALUES
# --------------------------------------------------

def get_leave_values(leave):
    if not leave:
        return None

    fields = [
        "id",
        "employee_id",
        "leave_type",
        "start_date",
        "end_date",
        "reason",
        "status",
    ]

    values = {}

    for field in fields:
        value = getattr(leave, field, None)

        if value is not None and not isinstance(
            value, (str, int, float, bool)
        ):
            value = str(value)

        values[field] = value

    return values


# --------------------------------------------------
# HELPER: CREATE LEAVE AUDIT LOG
# --------------------------------------------------

def log_leave(
    db: Session,
    current_user,
    action: str,
    leave,
    description: str,
    old_values=None,
    new_values=None,
):
    create_audit_log(
        db=db,
        user_id=getattr(current_user, "id", None),
        action=action,
        entity="Leave",
        entity_id=getattr(leave, "id", None),
        description=description,
        old_values=old_values,
        new_values=new_values,
    )


# --------------------------------------------------
# HELPER: GET LEAVE BY ID
# --------------------------------------------------

def get_leave_by_id(db: Session, leave_id: int):
    leaves = leave_service.get_leaves(db)

    for leave in leaves:
        if leave.id == leave_id:
            return leave

    return None


# --------------------------------------------------
# HELPER: SEND EMPLOYEE NOTIFICATION
# --------------------------------------------------

def send_employee_notification(
    db: Session,
    employee_id: int,
    title: str,
    message: str,
):
    notification_data = NotificationCreate(
        employee_id=employee_id,
        title=title,
        message=message,
        notification_type="leave",
    )

    return notification_service.create_notification(
        db=db,
        data=notification_data,
    )


# --------------------------------------------------
# HELPER: SEND NOTIFICATION TO ADMINS
# --------------------------------------------------

def notify_admins(
    db: Session,
    title: str,
    message: str,
):
    admins = db.query(User).filter(
        User.role == "admin",
        User.employee_id.isnot(None),
    ).all()

    for admin in admins:
        send_employee_notification(
            db=db,
            employee_id=admin.employee_id,
            title=title,
            message=message,
        )


# --------------------------------------------------
# 1. ADMIN: CREATE LEAVE
# --------------------------------------------------

@router.post(
    "/",
    response_model=LeaveResponse,
    status_code=201,
    dependencies=[Depends(require_admin)]
)
def create_leave(
    data: LeaveCreate,
    current_user=Depends(require_admin),
    db: Session = Depends(get_db),
):
    try:
        leave = leave_service.create_leave(db, data)

        log_leave(
            db=db,
            current_user=current_user,
            action="CREATE",
            leave=leave,
            description="Leave record created by admin",
            new_values=get_leave_values(leave),
        )

        send_employee_notification(
            db=db,
            employee_id=leave.employee_id,
            title="Leave Created",
            message=(
                f"An admin created a leave record for you "
                f"from {leave.start_date} to {leave.end_date}."
            ),
        )

        return leave

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        )


# --------------------------------------------------
# 2. ADMIN: GET ALL LEAVES
# --------------------------------------------------

@router.get(
    "/",
    response_model=list[LeaveResponse],
    dependencies=[Depends(require_admin)]
)
def get_leaves(
    employee_id: int = None,
    status: str = None,
    db: Session = Depends(get_db),
):
    return leave_service.get_leaves(
        db,
        employee_id=employee_id,
        status=status,
    )


# --------------------------------------------------
# 3. ADMIN: APPROVE OR REJECT LEAVE
# --------------------------------------------------

@router.put(
    "/{leave_id}/status",
    response_model=LeaveResponse,
)
def update_leave_status(
    leave_id: int,
    data: LeaveStatusUpdate,
    current_user=Depends(require_admin),
    db: Session = Depends(get_db),
):
    try:
        existing_leave = get_leave_by_id(db, leave_id)

        if not existing_leave:
            raise HTTPException(
                status_code=404,
                detail="Leave request not found",
            )

        old_values = get_leave_values(existing_leave)
        old_status = existing_leave.status

        leave = leave_service.update_leave_status(
            db,
            leave_id,
            data.status,
            admin_id=current_user.id,
        )

        if not leave:
            raise HTTPException(
                status_code=404,
                detail="Leave request not found",
            )

        log_leave(
            db=db,
            current_user=current_user,
            action="UPDATE",
            leave=leave,
            description=f"Leave status changed to {data.status}",
            old_values=old_values,
            new_values=get_leave_values(leave),
        )

        # Notify employee only if status actually changed
        if str(old_status).lower() != str(leave.status).lower():

            status_value = str(leave.status).lower()

            if status_value == "approved":
                send_employee_notification(
                    db=db,
                    employee_id=leave.employee_id,
                    title="Leave Approved",
                    message=(
                        f"Your leave request from {leave.start_date} "
                        f"to {leave.end_date} has been approved."
                    ),
                )

            elif status_value == "rejected":
                send_employee_notification(
                    db=db,
                    employee_id=leave.employee_id,
                    title="Leave Rejected",
                    message=(
                        f"Your leave request from {leave.start_date} "
                        f"to {leave.end_date} has been rejected."
                    ),
                )

        return leave

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        )


# --------------------------------------------------
# 4. EMPLOYEE: APPLY FOR LEAVE
# --------------------------------------------------

@router.post(
    "/my-leaves",
    response_model=LeaveResponse,
    status_code=201,
)
def apply_my_leave(
    data: LeaveCreate,
    current_user=Depends(require_employee),
    db: Session = Depends(get_db),
):
    data = data.model_copy(
        update={
            "employee_id": current_user.employee_id
        }
    )

    try:
        leave = leave_service.create_leave(db, data)

        log_leave(
            db=db,
            current_user=current_user,
            action="CREATE",
            leave=leave,
            description="Employee applied for leave",
            new_values=get_leave_values(leave),
        )

        # Notify Admins
        notify_admins(
            db=db,
            title="New Leave Request",
            message=(
                f"Employee ID {leave.employee_id} applied for leave "
                f"from {leave.start_date} to {leave.end_date}."
            ),
        )

        return leave

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        )


# --------------------------------------------------
# 5. EMPLOYEE: GET MY LEAVES
# --------------------------------------------------

@router.get(
    "/my-leaves",
    response_model=list[LeaveResponse],
)
def my_leaves(
    current_user=Depends(require_employee),
    db: Session = Depends(get_db),
):
    return leave_service.get_leaves(
        db,
        employee_id=current_user.employee_id,
    )


# --------------------------------------------------
# 6. EMPLOYEE: CANCEL LEAVE
# --------------------------------------------------

@router.put(
    "/{leave_id}/cancel",
    response_model=LeaveResponse,
)
def cancel_my_leave(
    leave_id: int,
    current_user=Depends(require_employee),
    db: Session = Depends(get_db),
):
    try:
        existing_leave = get_leave_by_id(db, leave_id)

        if not existing_leave:
            raise HTTPException(
                status_code=404,
                detail="Leave request not found",
            )

        old_values = get_leave_values(existing_leave)

        leave = leave_service.cancel_leave(
            db=db,
            leave_id=leave_id,
            employee_id=current_user.employee_id,
        )

        if leave is None:
            raise HTTPException(
                status_code=404,
                detail="Leave request not found",
            )

        log_leave(
            db=db,
            current_user=current_user,
            action="UPDATE",
            leave=leave,
            description="Employee cancelled leave",
            old_values=old_values,
            new_values=get_leave_values(leave),
        )

        # Notify Admins
        notify_admins(
            db=db,
            title="Leave Cancelled",
            message=(
                f"Employee ID {leave.employee_id} cancelled leave "
                f"from {leave.start_date} to {leave.end_date}."
            ),
        )

        # Notify employee
        send_employee_notification(
            db=db,
            employee_id=leave.employee_id,
            title="Leave Cancelled",
            message=(
                f"Your leave request from {leave.start_date} "
                f"to {leave.end_date} has been cancelled."
            ),
        )

        return leave

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        )