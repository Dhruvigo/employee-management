from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.models.payroll import Payroll
from app.models.employee import Employee

from app.schemas.payroll import (
    PayrollCreate,
    PayrollUpdate
)


def validate_salary_components(
    basic_salary: Decimal,
    allowances: Decimal,
    deductions: Decimal
):
    if basic_salary < Decimal("0.00"):
        raise ValueError("Basic salary cannot be negative")

    if allowances < Decimal("0.00"):
        raise ValueError("Allowances cannot be negative")

    if deductions < Decimal("0.00"):
        raise ValueError("Deductions cannot be negative")

    net_salary = basic_salary + allowances - deductions

    if net_salary < Decimal("0.00"):
        raise ValueError(
            "Deductions cannot exceed total earnings"
        )

    return net_salary


def create_payroll(
    db: Session,
    payroll_data: PayrollCreate
):
    employee = db.query(Employee).filter(
        Employee.id == payroll_data.employee_id
    ).first()

    if not employee:
        raise ValueError("Employee not found")

    if employee.status != "active":
        raise ValueError(
            "Cannot create payroll for inactive employee"
        )

    net_salary = validate_salary_components(
        payroll_data.basic_salary,
        payroll_data.allowances,
        payroll_data.deductions
    )

    try:
        payroll = Payroll(
            employee_id=payroll_data.employee_id,
            month=payroll_data.month,
            year=payroll_data.year,
            basic_salary=payroll_data.basic_salary,
            allowances=payroll_data.allowances,
            deductions=payroll_data.deductions,
            net_salary=net_salary,
            status="pending"
        )

        db.add(payroll)
        db.commit()
        db.refresh(payroll)

        return payroll

    except IntegrityError:
        db.rollback()
        raise ValueError(
            "Payroll already exists for this employee and month"
        )


def get_all_payrolls(
    db: Session,
    employee_id: int | None = None,
    month: int | None = None,
    year: int | None = None,
    status: str | None = None
):
    query = db.query(Payroll)

    if employee_id is not None:
        query = query.filter(
            Payroll.employee_id == employee_id
        )

    if month is not None:
        query = query.filter(
            Payroll.month == month
        )

    if year is not None:
        query = query.filter(
            Payroll.year == year
        )

    if status is not None:
        query = query.filter(
            Payroll.status == status
        )

    return query.order_by(
        Payroll.year.desc(),
        Payroll.month.desc(),
        Payroll.id.desc()
    ).all()


def get_payroll_by_id(
    db: Session,
    payroll_id: int
):
    return db.query(Payroll).filter(
        Payroll.id == payroll_id
    ).first()


def update_payroll(
    db: Session,
    payroll_id: int,
    payroll_data: PayrollUpdate
):
    payroll = get_payroll_by_id(db, payroll_id)

    if not payroll:
        raise ValueError("Payroll not found")

    if payroll.status != "pending":
        raise ValueError(
            "Only pending payroll can be updated"
        )

    update_data = payroll_data.model_dump(
        exclude_unset=True
    )

    # Validate employee if employee_id is being changed
    if "employee_id" in update_data:
        employee = db.query(Employee).filter(
            Employee.id == update_data["employee_id"]
        ).first()

        if not employee:
            raise ValueError("Employee not found")

        if employee.status != "active":
            raise ValueError(
                "Cannot assign payroll to inactive employee"
            )

    try:
        for field, value in update_data.items():
            if value is not None:
                setattr(payroll, field, value)

        # Recalculate net salary
        payroll.net_salary = validate_salary_components(
            payroll.basic_salary,
            payroll.allowances,
            payroll.deductions
        )

        db.commit()
        db.refresh(payroll)

        return payroll

    except IntegrityError:
        db.rollback()
        raise ValueError(
            "Payroll already exists for this employee and month"
        )

    except ValueError:
        db.rollback()
        raise


def update_payroll_status(
    db: Session,
    payroll_id: int,
    status: str,
    admin_id: int
):
    payroll = get_payroll_by_id(db, payroll_id)

    if not payroll:
        raise ValueError("Payroll not found")

    if status not in ["approved", "rejected"]:
        raise ValueError("Invalid payroll status")

    if payroll.status not in ["pending", "rejected"]:
        raise ValueError(
            "Only pending or rejected payroll can be updated"
        )

    payroll.status = status

    if status == "approved":
        payroll.approved_by = admin_id
        payroll.approved_at = datetime.now(timezone.utc)

    else:
        payroll.approved_by = None
        payroll.approved_at = None

    try:
        db.commit()
        db.refresh(payroll)

        return payroll

    except Exception:
        db.rollback()
        raise


def mark_payroll_as_paid(
    db: Session,
    payroll_id: int
):
    payroll = get_payroll_by_id(db, payroll_id)

    if not payroll:
        raise ValueError("Payroll not found")

    if payroll.status != "approved":
        raise ValueError(
            "Only approved payroll can be marked as paid"
        )

    payroll.status = "paid"
    payroll.paid_at = datetime.now(timezone.utc)

    try:
        db.commit()
        db.refresh(payroll)

        return payroll

    except Exception:
        db.rollback()
        raise


def get_employee_payslips(
    db: Session,
    employee_id: int
):
    return db.query(Payroll).filter(
        Payroll.employee_id == employee_id,
        Payroll.status == "paid"
    ).order_by(
        Payroll.year.desc(),
        Payroll.month.desc()
    ).all()
