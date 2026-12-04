from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.employee_salary import EmployeeSalary
from app.models.employee import Employee
from app.models.salary_structure import SalaryStructure
from app.schemas.employee_salary import (
    EmployeeSalaryCreate,
    EmployeeSalaryUpdate,
)


SALARY_FIELDS = [
    "basic_salary",
    "hra",
    "da",
    "ta",
    "other_allowances",
    "pf_deduction",
    "professional_tax",
    "other_deductions",
]


def create_employee_salary(
    db: Session,
    salary_data: EmployeeSalaryCreate,
):
    employee = db.query(Employee).filter(
        Employee.id == salary_data.employee_id
    ).first()

    if not employee:
        raise HTTPException(
            status_code=404,
            detail="Employee not found.",
        )

    structure = db.query(SalaryStructure).filter(
        SalaryStructure.id == salary_data.salary_structure_id
    ).first()

    if not structure:
        raise HTTPException(
            status_code=404,
            detail="Salary structure not found.",
        )

    if not structure.is_active:
        raise HTTPException(
            status_code=400,
            detail="Cannot assign an inactive salary structure.",
        )

    # Prevent overlapping active salary periods for the same employee.
    existing_assignments = db.query(EmployeeSalary).filter(
        EmployeeSalary.employee_id == salary_data.employee_id,
        EmployeeSalary.is_active.is_(True),
    ).all()

    for existing in existing_assignments:
        existing_end = existing.effective_to

        if (
            salary_data.effective_to is None
            or existing_end is None
            or salary_data.effective_from <= existing_end
        ):
            if (
                existing_end is None
                or salary_data.effective_to is None
                or existing.effective_from <= salary_data.effective_to
            ):
                raise HTTPException(
                    status_code=409,
                    detail="An active salary assignment already overlaps this period.",
                )

    data = salary_data.model_dump()

    # Use salary structure defaults unless an override was supplied.
    for field in SALARY_FIELDS:
        if data[field] is None:
            data[field] = getattr(structure, field)

    assignment = EmployeeSalary(**data)

    db.add(assignment)
    db.commit()
    db.refresh(assignment)

    return assignment


def get_employee_salary_by_id(
    db: Session,
    salary_id: int,
):
    assignment = db.query(EmployeeSalary).filter(
        EmployeeSalary.id == salary_id
    ).first()

    if not assignment:
        raise HTTPException(
            status_code=404,
            detail="Employee salary assignment not found.",
        )

    return assignment


def get_employee_salary_history(
    db: Session,
    employee_id: int,
):
    employee = db.query(Employee).filter(
        Employee.id == employee_id
    ).first()

    if not employee:
        raise HTTPException(
            status_code=404,
            detail="Employee not found.",
        )

    return (
        db.query(EmployeeSalary)
        .filter(EmployeeSalary.employee_id == employee_id)
        .order_by(EmployeeSalary.effective_from.desc())
        .all()
    )


def get_all_employee_salaries(
    db: Session,
    skip: int = 0,
    limit: int = 10,
):
    return (
        db.query(EmployeeSalary)
        .order_by(EmployeeSalary.id.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )


def update_employee_salary(
    db: Session,
    salary_id: int,
    update_data: EmployeeSalaryUpdate,
):
    assignment = get_employee_salary_by_id(db, salary_id)

    data = update_data.model_dump(exclude_unset=True)

    effective_from = data.get(
        "effective_from",
        assignment.effective_from,
    )
    effective_to = data.get(
        "effective_to",
        assignment.effective_to,
    )

    if effective_to is not None and effective_to < effective_from:
        raise HTTPException(
            status_code=400,
            detail="effective_to must be greater than or equal to effective_from.",
        )

    if "salary_structure_id" in data:
        structure = db.query(SalaryStructure).filter(
            SalaryStructure.id == data["salary_structure_id"]
        ).first()

        if not structure:
            raise HTTPException(
                status_code=404,
                detail="Salary structure not found.",
            )

        if not structure.is_active:
            raise HTTPException(
                status_code=400,
                detail="Cannot assign an inactive salary structure.",
            )

    for field, value in data.items():
        setattr(assignment, field, value)

    db.commit()
    db.refresh(assignment)

    return assignment


def deactivate_employee_salary(
    db: Session,
    salary_id: int,
):
    assignment = get_employee_salary_by_id(db, salary_id)

    assignment.is_active = False

    db.commit()
    db.refresh(assignment)

    return assignment
