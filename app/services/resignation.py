from datetime import date

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.resignation import Resignation
from app.schemas.resignation import (
    ResignationCreate,
    ResignationUpdate,
    ResignationDecision,
)


def create_resignation(
    db: Session,
    employee_id: int,
    resignation_data: ResignationCreate,
):
    existing = (
        db.query(Resignation)
        .filter(
            Resignation.employee_id == employee_id,
            Resignation.status == "pending",
        )
        .first()
    )

    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="You already have a pending resignation request.",
        )

    resignation = Resignation(
        employee_id=employee_id,
        resignation_date=resignation_data.resignation_date,
        last_working_day=resignation_data.last_working_day,
        reason=resignation_data.reason,
        status="pending",
    )

    db.add(resignation)
    db.commit()
    db.refresh(resignation)

    return resignation


def get_resignation_by_id(db: Session, resignation_id: int):
    resignation = (
        db.query(Resignation)
        .filter(Resignation.id == resignation_id)
        .first()
    )

    if not resignation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resignation request not found.",
        )

    return resignation


def get_employee_resignations(db: Session, employee_id: int):
    return (
        db.query(Resignation)
        .filter(Resignation.employee_id == employee_id)
        .order_by(Resignation.created_at.desc())
        .all()
    )


def get_all_resignations(db: Session):
    return (
        db.query(Resignation)
        .order_by(Resignation.created_at.desc())
        .all()
    )


def update_resignation(
    db: Session,
    resignation_id: int,
    update_data: ResignationUpdate,
):
    resignation = get_resignation_by_id(db, resignation_id)

    if resignation.status != "pending":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only pending resignation requests can be updated.",
        )

    data = update_data.model_dump(exclude_unset=True)

    resignation_date = data.get(
        "resignation_date",
        resignation.resignation_date,
    )
    last_working_day = data.get(
        "last_working_day",
        resignation.last_working_day,
    )

    if last_working_day < resignation_date:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Last working day cannot be before resignation date.",
        )

    for field, value in data.items():
        setattr(resignation, field, value)

    db.commit()
    db.refresh(resignation)

    return resignation


def decide_resignation(
    db: Session,
    resignation_id: int,
    reviewer_id: int,
    decision: ResignationDecision,
):
    resignation = get_resignation_by_id(db, resignation_id)

    if resignation.status != "pending":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only pending resignation requests can be approved or rejected.",
        )

    resignation.status = decision.status
    resignation.approved_by = reviewer_id
    resignation.admin_comments = decision.admin_comments

    db.commit()
    db.refresh(resignation)

    return resignation


def withdraw_resignation(db: Session, resignation_id: int):
    resignation = get_resignation_by_id(db, resignation_id)

    if resignation.status != "pending":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only pending resignation requests can be withdrawn.",
        )

    resignation.status = "withdrawn"

    db.commit()
    db.refresh(resignation)

    return resignation


def update_exit_interview_feedback(
    db: Session,
    resignation_id: int,
    feedback: str,
):
    resignation = get_resignation_by_id(db, resignation_id)

    if resignation.status != "approved":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Exit interview feedback can only be added to approved resignations.",
        )

    resignation.exit_interview_feedback = feedback

    db.commit()
    db.refresh(resignation)

    return resignation
