from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.salary_structure import SalaryStructure
from app.schemas.salary_structure import (
    SalaryStructureCreate,
    SalaryStructureUpdate,
)


def create_salary_structure(
    db: Session,
    structure_data: SalaryStructureCreate,
):
    existing_structure = (
        db.query(SalaryStructure)
        .filter(SalaryStructure.name == structure_data.name)
        .first()
    )

    if existing_structure:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Salary structure with this name already exists.",
        )

    structure = SalaryStructure(**structure_data.model_dump())

    db.add(structure)
    db.commit()
    db.refresh(structure)

    return structure


def get_salary_structure_by_id(
    db: Session,
    structure_id: int,
):
    structure = (
        db.query(SalaryStructure)
        .filter(SalaryStructure.id == structure_id)
        .first()
    )

    if not structure:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Salary structure not found.",
        )

    return structure


def get_all_salary_structures(
    db: Session,
    skip: int = 0,
    limit: int = 10,
    active_only: bool = False,
):
    query = db.query(SalaryStructure)

    if active_only:
        query = query.filter(SalaryStructure.is_active.is_(True))

    return (
        query.order_by(SalaryStructure.id.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )


def update_salary_structure(
    db: Session,
    structure_id: int,
    update_data: SalaryStructureUpdate,
):
    structure = get_salary_structure_by_id(db, structure_id)

    data = update_data.model_dump(exclude_unset=True)

    if "name" in data and data["name"] is not None:
        existing_structure = (
            db.query(SalaryStructure)
            .filter(
                SalaryStructure.name == data["name"],
                SalaryStructure.id != structure_id,
            )
            .first()
        )

        if existing_structure:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Salary structure with this name already exists.",
            )

    for field, value in data.items():
        setattr(structure, field, value)

    db.commit()
    db.refresh(structure)

    return structure


def delete_salary_structure(
    db: Session,
    structure_id: int,
):
    structure = get_salary_structure_by_id(db, structure_id)

    structure.is_active = False

    db.commit()
    db.refresh(structure)

    return structure
