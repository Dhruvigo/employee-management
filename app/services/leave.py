
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.leave import Leave
from app.models.employee import Employee
from app.models.notification import Notification
from app.schemas.leave import LeaveCreate

# Keep these imports from the actual locations in your project:
# from app.models.leave_balance import LeaveBalance
# from app.services.leave_balance import get_leave_days_by_year


# --------------------------------------------------
# HELPER: CREATE NOTIFICATION
# --------------------------------------------------
def send_leave_notification(
    db: Session,
    employee_id: int,
    title: str,
    message: str
):
    notification = Notification(
        employee_id=employee_id,
        title=title,
        message=message,
        notification_type="leave",
        is_read=False
    )

    db.add(notification)

    # Do NOT commit here.
    # The caller commits the leave and notification together.


# --------------------------------------------------
# 1. CREATE LEAVE REQUEST
# --------------------------------------------------
def create_leave(db: Session, data: LeaveCreate):

    try:
        employee = (
            db.query(Employee)
            .filter(Employee.id == data.employee_id)
            .first()
        )

        if not employee:
            raise ValueError("Employee not found")

        leave = Leave(**data.model_dump())

        db.add(leave)
        db.flush()

        send_leave_notification(
            db=db,
            employee_id=leave.employee_id,
            title="Leave Request Submitted",
            message=(
                "Your leave request has been submitted successfully "
                "and is waiting for approval."
            )
        )

        db.commit()
        db.refresh(leave)

        return leave

    except Exception:
        db.rollback()
        raise


# --------------------------------------------------
# 2. GET LEAVE REQUESTS
# --------------------------------------------------
def get_leaves(db: Session, employee_id=None, status=None):

    query = db.query(Leave)

    if employee_id is not None:
        query = query.filter(
            Leave.employee_id == employee_id
        )

    if status:
        query = query.filter(
            Leave.status == status
        )

    return query.order_by(Leave.id.desc()).all()


# --------------------------------------------------
# 3. APPROVE OR REJECT LEAVE
# --------------------------------------------------
def update_leave_status(
    db: Session,
    leave_id: int,
    status: str,
    admin_id: int
):

    try:
        leave = (
            db.query(Leave)
            .filter(Leave.id == leave_id)
            .with_for_update()
            .first()
        )

        if not leave:
            return None

        if leave.status != "pending":
            raise ValueError("Leave request already reviewed")

        if status not in ["approved", "rejected"]:
            raise ValueError(
                "Status must be approved or rejected"
            )

        leave.status = status
        leave.reviewed_by = admin_id
        leave.reviewed_at = datetime.now(timezone.utc)

        if status == "approved":
            send_leave_notification(
                db=db,
                employee_id=leave.employee_id,
                title="Leave Approved",
                message="Your leave request has been approved."
            )

        elif status == "rejected":
            send_leave_notification(
                db=db,
                employee_id=leave.employee_id,
                title="Leave Rejected",
                message="Your leave request has been rejected."
            )

        db.commit()
        db.refresh(leave)

        return leave

    except Exception:
        db.rollback()
        raise


# --------------------------------------------------
# 4. CANCEL LEAVE REQUEST AND RESTORE BALANCE
# --------------------------------------------------
def cancel_leave(
    db: Session,
    leave_id: int,
    employee_id: int
):

    try:
        # Lock the leave request
        leave = (
            db.query(Leave)
            .filter(
                Leave.id == leave_id,
                Leave.employee_id == employee_id
            )
            .with_for_update()
            .first()
        )

        if not leave:
            return None

        if leave.status == "cancelled":
            raise ValueError(
                "Leave request is already cancelled"
            )

        if leave.status == "rejected":
            raise ValueError(
                "Rejected leave cannot be cancelled"
            )

        if leave.status not in ["pending", "approved"]:
            raise ValueError("Invalid leave status")

        # Restore balance only for previously approved leave
        if leave.status == "approved":

            days_by_year = get_leave_days_by_year(
                leave.start_date,
                leave.end_date
            )

            balances = {}

            # Check all balances before restoring any
            for year, days in days_by_year.items():

                balance = (
                    db.query(LeaveBalance)
                    .filter(
                        LeaveBalance.employee_id == employee_id,
                        LeaveBalance.leave_type == leave.leave_type,
                        LeaveBalance.year == year
                    )
                    .with_for_update()
                    .first()
                )

                if not balance:
                    raise ValueError(
                        f"Leave balance not found for {year}"
                    )

                if balance.used_days < days:
                    raise ValueError(
                        f"Cannot restore balance for {year}. "
                        "Used leave days are less than the days to restore."
                    )

                balances[year] = balance

            # Restore leave days
            for year, days in days_by_year.items():
                balances[year].used_days -= days

        # Mark request as cancelled
        leave.status = "cancelled"

        send_leave_notification(
            db=db,
            employee_id=leave.employee_id,
            title="Leave Cancelled",
            message="Your leave request has been cancelled successfully."
        )

        db.commit()
        db.refresh(leave)

        return leave

    except Exception:
        db.rollback()
        raise
