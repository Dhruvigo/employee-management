from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.salary_structure import (
    SalaryStructureCreate,
    SalaryStructureUpdate,
    SalaryStructureResponse,
)
from app.services.salary_structure import (
    create_salary_structure,
    get_salary_structure_by_id,
    get_all_salary_structures,
    update_salary_structure,
    delete_salary_structure,
)
from app.services.audit_log import create_audit_log

router = APIRouter(
    prefix="/api/salary-structures",
    tags=["Salary Structures"],
)


# -----------------------------------------
# HELPER: GET JSON-SAFE SALARY STRUCTURE VALUES
# -----------------------------------------

def get_salary_structure_values(structure):
    if not structure:
        return None

    fields = [
        "id",
        "name",
        "description",
        "basic_salary",
        "allowances",
        "deductions",
        "gross_salary",
        "net_salary",
        "is_active",
        "status",
    ]

    values = {}

    for field in fields:
        if hasattr(structure, field):
            value = getattr(structure, field)

            if value is not None and not isinstance(
                value, (str, int, float, bool)
            ):
                value = str(value)

            values[field] = value

    return values


# -----------------------------------------
# HELPER: CREATE AUDIT LOG
# -----------------------------------------

def log_salary_structure(
    db: Session,
    action: str,
    structure,
    description: str,
    old_values=None,
    new_values=None,
):
    create_audit_log(
        db=db,
        user_id=None,
        action=action,
        entity="SalaryStructure",
        entity_id=structure.id,
        description=description,
        old_values=old_values,
        new_values=new_values,
    )


# -----------------------------------------
# CREATE SALARY STRUCTURE
# -----------------------------------------

@router.post(
    "/",
    response_model=SalaryStructureResponse,
    status_code=201,
)
def create_salary_structure_api(
    structure_data: SalaryStructureCreate,
    db: Session = Depends(get_db),
):
    structure = create_salary_structure(db, structure_data)

    log_salary_structure(
        db=db,
        action="CREATE",
        structure=structure,
        description="Salary structure created",
        new_values=get_salary_structure_values(structure),
    )

    return structure


# -----------------------------------------
# GET ALL SALARY STRUCTURES
# -----------------------------------------

@router.get(
    "/",
    response_model=list[SalaryStructureResponse],
)
def get_all_salary_structures_api(
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    active_only: bool = Query(False),
    db: Session = Depends(get_db),
):
    return get_all_salary_structures(
        db,
        skip=skip,
        limit=limit,
        active_only=active_only,
    )


# -----------------------------------------
# GET SALARY STRUCTURE BY ID
# -----------------------------------------

@router.get(
    "/{structure_id}",
    response_model=SalaryStructureResponse,
)
def get_salary_structure_api(
    structure_id: int,
    db: Session = Depends(get_db),
):
    return get_salary_structure_by_id(db, structure_id)


# -----------------------------------------
# UPDATE SALARY STRUCTURE
# -----------------------------------------

@router.put(
    "/{structure_id}",
    response_model=SalaryStructureResponse,
)
def update_salary_structure_api(
    structure_id: int,
    update_data: SalaryStructureUpdate,
    db: Session = Depends(get_db),
):
    existing_structure = get_salary_structure_by_id(
        db,
        structure_id
    )

    old_values = get_salary_structure_values(existing_structure)

    structure = update_salary_structure(
        db,
        structure_id,
        update_data,
    )

    log_salary_structure(
        db=db,
        action="UPDATE",
        structure=structure,
        description="Salary structure updated",
        old_values=old_values,
        new_values=get_salary_structure_values(structure),
    )

    return structure


# -----------------------------------------
# DELETE SALARY STRUCTURE
# -----------------------------------------

@router.delete(
    "/{structure_id}",
    response_model=SalaryStructureResponse,
)
def delete_salary_structure_api(
    structure_id: int,
    db: Session = Depends(get_db),
):
    existing_structure = get_salary_structure_by_id(
        db,
        structure_id
    )

    old_values = get_salary_structure_values(existing_structure)

    structure = delete_salary_structure(
        db,
        structure_id,
    )

    log_salary_structure(
        db=db,
        action="DELETE",
        structure=structure,
        description="Salary structure deleted",
        old_values=old_values,
        new_values=None,
    )

    return structure
