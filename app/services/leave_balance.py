from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.models.leave_balance import LeaveBalance
from app.models.employee import Employee

from app.schemas.leave_balance import (
    LeaveBalanceCreate,
    LeaveBalanceUpdate
)


def create_leave_balance(
    db: Session,
    balance_data: LeaveBalanceCreate
):
    employee = db.query(Employee).filter(
        Employee.id == balance_data.employee_id
    ).first()

    if not employee:
        raise ValueError("Employee not found")

    existing = db.query(LeaveBalance).filter(
        LeaveBalance.employee_id == balance_data.employee_id,
        LeaveBalance.leave_type == balance_data.leave_type,
        LeaveBalance.year == balance_data.year
    ).first()

    if existing:
        raise ValueError(
            "Leave balance already exists for this employee and year"
        )

    balance = LeaveBalance(
        employee_id=balance_data.employee_id,
        leave_type=balance_data.leave_type.strip(),
        year=balance_data.year,
        allocated_days=balance_data.allocated_days,
        used_days=0
    )

    try:
        db.add(balance)
        db.commit()
        db.refresh(balance)
        return balance

    except IntegrityError:
        db.rollback()
        raise ValueError("Leave balance already exists")


def get_all_leave_balances(
    db: Session,
    employee_id: int | None = None,
    leave_type: str | None = None,
    year: int | None = None
):
    query = db.query(LeaveBalance)

    if employee_id is not None:
        query = query.filter(
            LeaveBalance.employee_id == employee_id
        )

    if leave_type is not None:
        query = query.filter(
            LeaveBalance.leave_type == leave_type
        )

    if year is not None:
        query = query.filter(
            LeaveBalance.year == year
        )

    return query.order_by(
        LeaveBalance.year.desc(),
        LeaveBalance.employee_id.asc(),
        LeaveBalance.leave_type.asc()
    ).all()


def get_leave_balance_by_id(
    db: Session,
    balance_id: int
):
    return db.query(LeaveBalance).filter(
        LeaveBalance.id == balance_id
    ).first()


def get_employee_leave_balances(
    db: Session,
    employee_id: int,
    year: int
):
    return db.query(LeaveBalance).filter(
        LeaveBalance.employee_id == employee_id,
        LeaveBalance.year == year
    ).order_by(
        LeaveBalance.leave_type.asc()
    ).all()


def update_leave_balance(
    db: Session,
    balance_id: int,
    balance_data: LeaveBalanceUpdate
):
    balance = get_leave_balance_by_id(db, balance_id)

    if not balance:
        raise ValueError("Leave balance not found")

    if balance_data.allocated_days < balance.used_days:
        raise ValueError(
            "Allocated days cannot be less than already used days"
        )

    balance.allocated_days = balance_data.allocated_days

    db.commit()
    db.refresh(balance)

    return balance


def deduct_leave_balance(
    db: Session,
    employee_id: int,
    leave_type: str,
    year: int,
    days: int
):
    balance = db.query(LeaveBalance).filter(
        LeaveBalance.employee_id == employee_id,
        LeaveBalance.leave_type == leave_type,
        LeaveBalance.year == year
    ).with_for_update().first()

    if not balance:
        raise ValueError(
            f"No {leave_type} balance found for employee"
        )

    remaining_days = (
        balance.allocated_days - balance.used_days
    )

    if days > remaining_days:
        raise ValueError("Insufficient leave balance")

    balance.used_days += days

    return balance


def restore_leave_balance(
    db: Session,
    employee_id: int,
    leave_type: str,
    year: int,
    days: int
):
    balance = db.query(LeaveBalance).filter(
        LeaveBalance.employee_id == employee_id,
        LeaveBalance.leave_type == leave_type,
        LeaveBalance.year == year
    ).with_for_update().first()

    if not balance:
        raise ValueError("Leave balance not found")

    if days > balance.used_days:
        raise ValueError("Invalid leave restoration amount")

    balance.used_days -= days

    return balance
