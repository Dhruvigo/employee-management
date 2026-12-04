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

router = APIRouter(
    prefix="/api/salary-structures",
    tags=["Salary Structures"],
)


@router.post(
    "/",
    response_model=SalaryStructureResponse,
    status_code=201,
)
def create_salary_structure_api(
    structure_data: SalaryStructureCreate,
    db: Session = Depends(get_db),
):
    return create_salary_structure(db, structure_data)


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


@router.get(
    "/{structure_id}",
    response_model=SalaryStructureResponse,
)
def get_salary_structure_api(
    structure_id: int,
    db: Session = Depends(get_db),
):
    return get_salary_structure_by_id(db, structure_id)


@router.put(
    "/{structure_id}",
    response_model=SalaryStructureResponse,
)
def update_salary_structure_api(
    structure_id: int,
    update_data: SalaryStructureUpdate,
    db: Session = Depends(get_db),
):
    return update_salary_structure(
        db,
        structure_id,
        update_data,
    )


@router.delete(
    "/{structure_id}",
    response_model=SalaryStructureResponse,
)
def delete_salary_structure_api(
    structure_id: int,
    db: Session = Depends(get_db),
):
    return delete_salary_structure(db, structure_id)
