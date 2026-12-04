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

router = APIRouter(
    prefix="/api/employee-salaries",
    tags=["Employee Salaries"],
)


@router.post("/", response_model=EmployeeSalaryResponse, status_code=201)
def create_employee_salary_api(
    salary_data: EmployeeSalaryCreate,
    db: Session = Depends(get_db),
):
    return create_employee_salary(db, salary_data)


@router.get("/", response_model=list[EmployeeSalaryResponse])
def get_all_employee_salaries_api(
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db),
):
    return get_all_employee_salaries(db, skip, limit)


@router.get("/employee/{employee_id}/history",
            response_model=list[EmployeeSalaryResponse])
def get_employee_salary_history_api(
    employee_id: int,
    db: Session = Depends(get_db),
):
    return get_employee_salary_history(db, employee_id)


@router.get("/{salary_id}", response_model=EmployeeSalaryResponse)
def get_employee_salary_api(
    salary_id: int,
    db: Session = Depends(get_db),
):
    return get_employee_salary_by_id(db, salary_id)


@router.put("/{salary_id}", response_model=EmployeeSalaryResponse)
def update_employee_salary_api(
    salary_id: int,
    update_data: EmployeeSalaryUpdate,
    db: Session = Depends(get_db),
):
    return update_employee_salary(db, salary_id, update_data)


@router.delete("/{salary_id}", response_model=EmployeeSalaryResponse)
def deactivate_employee_salary_api(
    salary_id: int,
    db: Session = Depends(get_db),
):
    return deactivate_employee_salary(db, salary_id)
