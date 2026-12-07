from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.employee_salary import (
    EmployeeSalaryCreate,
    EmployeeSalaryUpdate,
    EmployeeSalaryResponse,
)
from app.services.employee_salary import (
    create_employee_salary,
    get_employee_salary_by_id,
    get_employee_salary_history,
    get_all_employee_salaries,
    update_employee_salary,
    deactivate_employee_salary,
)
from app.services.audit_log import create_audit_log


router = APIRouter(
    prefix="/api/employee-salaries",
    tags=["Employee Salaries"],
)


# -----------------------------------------
# HELPER: GET JSON-SAFE SALARY VALUES
# -----------------------------------------

def get_employee_salary_values(salary):
    if not salary:
        return None

    fields = [
        "id",
        "employee_id",
        "salary_structure_id",
        "basic_salary",
        "allowances",
        "deductions",
        "gross_salary",
        "net_salary",
        "effective_from",
        "effective_to",
        "is_active",
        "status",
    ]

    values = {}

    for field in fields:
        if hasattr(salary, field):
            value = getattr(salary, field)

            if value is not None and not isinstance(
                value, (str, int, float, bool)
            ):
                value = str(value)

            values[field] = value

    return values


# -----------------------------------------
# HELPER: CREATE AUDIT LOG
# -----------------------------------------

def log_employee_salary(
    db: Session,
    action: str,
    salary,
    description: str,
    old_values=None,
    new_values=None,
):
    create_audit_log(
        db=db,
        user_id=None,
        action=action,
        entity="EmployeeSalary",
        entity_id=salary.id,
        description=description,
        old_values=old_values,
        new_values=new_values,
    )


# -----------------------------------------
# CREATE EMPLOYEE SALARY ASSIGNMENT
# -----------------------------------------

@router.post("/", response_model=EmployeeSalaryResponse, status_code=201)
def create_employee_salary_api(
    salary_data: EmployeeSalaryCreate,
    db: Session = Depends(get_db),
):
    salary = create_employee_salary(db, salary_data)

    log_employee_salary(
        db=db,
        action="CREATE",
        salary=salary,
        description="Employee salary assignment created",
        new_values=get_employee_salary_values(salary),
    )

    return salary


# -----------------------------------------
# GET ALL EMPLOYEE SALARY ASSIGNMENTS
# -----------------------------------------

@router.get("/", response_model=list[EmployeeSalaryResponse])
def get_all_employee_salaries_api(
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db),
):
    return get_all_employee_salaries(db, skip, limit)


# -----------------------------------------
# GET EMPLOYEE SALARY HISTORY
# -----------------------------------------

@router.get(
    "/employee/{employee_id}/history",
    response_model=list[EmployeeSalaryResponse]
)
def get_employee_salary_history_api(
    employee_id: int,
    db: Session = Depends(get_db),
):
    return get_employee_salary_history(db, employee_id)


# -----------------------------------------
# GET EMPLOYEE SALARY BY ID
# -----------------------------------------

@router.get("/{salary_id}", response_model=EmployeeSalaryResponse)
def get_employee_salary_api(
    salary_id: int,
    db: Session = Depends(get_db),
):
    return get_employee_salary_by_id(db, salary_id)


# -----------------------------------------
# UPDATE EMPLOYEE SALARY ASSIGNMENT
# -----------------------------------------

@router.put("/{salary_id}", response_model=EmployeeSalaryResponse)
def update_employee_salary_api(
    salary_id: int,
    update_data: EmployeeSalaryUpdate,
    db: Session = Depends(get_db),
):
    existing_salary = get_employee_salary_by_id(db, salary_id)

    old_values = get_employee_salary_values(existing_salary)

    salary = update_employee_salary(
        db,
        salary_id,
        update_data
    )

    log_employee_salary(
        db=db,
        action="UPDATE",
        salary=salary,
        description="Employee salary assignment updated",
        old_values=old_values,
        new_values=get_employee_salary_values(salary),
    )

    return salary


# -----------------------------------------
# DEACTIVATE EMPLOYEE SALARY ASSIGNMENT
# -----------------------------------------

@router.delete("/{salary_id}", response_model=EmployeeSalaryResponse)
def deactivate_employee_salary_api(
    salary_id: int,
    db: Session = Depends(get_db),
):
    existing_salary = get_employee_salary_by_id(db, salary_id)

    old_values = get_employee_salary_values(existing_salary)

    salary = deactivate_employee_salary(
        db,
        salary_id
    )

    log_employee_salary(
        db=db,
        action="UPDATE",
        salary=salary,
        description="Employee salary assignment deactivated",
        old_values=old_values,
        new_values=get_employee_salary_values(salary),
    )

    return salary
