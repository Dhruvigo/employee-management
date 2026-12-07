from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.dependencies import require_admin
from app.database import get_db

from app.schemas.employee import (
    EmployeeCreate,
    EmployeeUpdate,
    EmployeeResponse,
    EmployeeListResponse,
)

from app.services import employee as employee_service
from app.services.audit_log import create_audit_log


router = APIRouter(
    prefix="/api/employees",
    tags=["Employees"],
    dependencies=[Depends(require_admin)],
)


# Helper: Convert values to JSON-safe format
def json_safe_salary(salary):
    return str(salary) if salary is not None else None


# 1. CREATE EMPLOYEE
@router.post("/", response_model=EmployeeResponse, status_code=201)
def create_employee(
    employee: EmployeeCreate,
    db: Session = Depends(get_db),
    current_user=Depends(require_admin),
):
    try:
        created_employee = employee_service.create_employee(db, employee)

        create_audit_log(
            db=db,
            user_id=getattr(current_user, "id", None),
            action="CREATE",
            entity="Employee",
            entity_id=created_employee.id,
            description="Employee created",
            old_values=None,
            new_values={
                "salary": json_safe_salary(created_employee.salary),
            },
        )

        return created_employee

    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error))


# 2. GET ALL EMPLOYEES
@router.get("/", response_model=EmployeeListResponse)
def get_employees(
    search: str = None,
    department_id: int = None,
    status: str = None,
    sort_by: str = "id",
    order: str = "asc",
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db),
):
    try:
        return employee_service.get_all_employees(
            db=db,
            search=search,
            department_id=department_id,
            status=status,
            sort_by=sort_by,
            order=order,
            page=page,
            limit=limit,
        )

    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))


# 3. GET EMPLOYEE BY ID
@router.get("/{employee_id}", response_model=EmployeeResponse)
def get_employee(
    employee_id: int,
    db: Session = Depends(get_db),
):
    employee = employee_service.get_employee_by_id(db, employee_id)

    if not employee:
        raise HTTPException(
            status_code=404,
            detail="Employee not found",
        )

    return employee


# 4. UPDATE EMPLOYEE
@router.put("/{employee_id}", response_model=EmployeeResponse)
def update_employee(
    employee_id: int,
    employee: EmployeeUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(require_admin),
):
    try:
        # Get existing employee before update
        existing_employee = employee_service.get_employee_by_id(
            db, employee_id
        )

        if not existing_employee:
            raise HTTPException(
                status_code=404,
                detail="Employee not found",
            )

        # Capture old salary
        old_salary = existing_employee.salary

        # Update employee
        updated_employee = employee_service.update_employee(
            db, employee_id, employee
        )

        if not updated_employee:
            raise HTTPException(
                status_code=404,
                detail="Employee not found",
            )

        # Capture new salary
        new_salary = updated_employee.salary

        # Create audit log
        create_audit_log(
            db=db,
            user_id=getattr(current_user, "id", None),
            action="UPDATE",
            entity="Employee",
            entity_id=updated_employee.id,
            description="Employee information updated",
            old_values={
                "salary": json_safe_salary(old_salary),
            },
            new_values={
                "salary": json_safe_salary(new_salary),
            },
        )

        return updated_employee

    except ValueError as error:
        raise HTTPException(
            status_code=409,
            detail=str(error),
        )


# 5. DELETE EMPLOYEE
@router.delete("/{employee_id}")
def delete_employee(
    employee_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(require_admin),
):
    # Get employee before deleting
    existing_employee = employee_service.get_employee_by_id(
        db, employee_id
    )

    if not existing_employee:
        raise HTTPException(
            status_code=404,
            detail="Employee not found",
        )

    # Capture employee data before deletion
    employee_salary = existing_employee.salary

    deleted = employee_service.delete_employee(db, employee_id)

    if not deleted:
        raise HTTPException(
            status_code=404,
            detail="Employee not found",
        )

    # Create audit log
    create_audit_log(
        db=db,
        user_id=getattr(current_user, "id", None),
        action="DELETE",
        entity="Employee",
        entity_id=employee_id,
        description="Employee deleted",
        old_values={
            "salary": json_safe_salary(employee_salary),
        },
        new_values=None,
    )

    return {
        "success": True,
        "message": "Employee deleted successfully",
    }
