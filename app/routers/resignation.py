from fastapi import APIRouter, Depends, status, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.core.dependencies import get_current_user, require_admin

from app.schemas.resignation import (
    ResignationCreate,
    ResignationUpdate,
    ResignationDecision,
    ExitInterviewUpdate,
    ResignationResponse,
)

from app.services.resignation import (
    create_resignation,
    get_resignation_by_id,
    get_employee_resignations,
    get_all_resignations,
    update_resignation,
    decide_resignation,
    withdraw_resignation,
    update_exit_interview_feedback,
)

router = APIRouter(
    prefix="/api/resignations",
    tags=["Resignations"],
)


# Employee submits resignation
@router.post(
    "/",
    response_model=ResignationResponse,
    status_code=status.HTTP_201_CREATED,
)
def submit_resignation(
    resignation_data: ResignationCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    if not current_user.employee_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User is not linked to an employee record.",
        )

    return create_resignation(
        db=db,
        employee_id=current_user.employee_id,
        resignation_data=resignation_data,
    )


# Employee gets own resignation history
@router.get(
    "/my",
    response_model=list[ResignationResponse],
)
def get_my_resignations(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    if not current_user.employee_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User is not linked to an employee record.",
        )

    return get_employee_resignations(
        db=db,
        employee_id=current_user.employee_id,
    )


# Admin gets all resignation requests
@router.get(
    "/",
    response_model=list[ResignationResponse],
)
def list_resignations(
    db: Session = Depends(get_db),
    current_user=Depends(require_admin),
):
    return get_all_resignations(db)


# Get resignation by ID
@router.get(
    "/{resignation_id}",
    response_model=ResignationResponse,
)
def get_resignation(
    resignation_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    resignation = get_resignation_by_id(db, resignation_id)

    if (
        current_user.role != "admin"
        and current_user.employee_id != resignation.employee_id
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not allowed to view this resignation.",
        )

    return resignation


# Employee updates own pending resignation
@router.put(
    "/{resignation_id}",
    response_model=ResignationResponse,
)
def edit_resignation(
    resignation_id: int,
    resignation_data: ResignationUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    resignation = get_resignation_by_id(db, resignation_id)

    if current_user.employee_id != resignation.employee_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not allowed to update this resignation.",
        )

    return update_resignation(
        db=db,
        resignation_id=resignation_id,
        update_data=resignation_data,
    )


# Admin approves or rejects resignation
@router.patch(
    "/{resignation_id}/decision",
    response_model=ResignationResponse,
)
def resignation_decision(
    resignation_id: int,
    decision: ResignationDecision,
    db: Session = Depends(get_db),
    current_user=Depends(require_admin),
):
    return decide_resignation(
        db=db,
        resignation_id=resignation_id,
        reviewer_id=current_user.id,
        decision=decision,
    )


# Employee withdraws pending resignation
@router.patch(
    "/{resignation_id}/withdraw",
    response_model=ResignationResponse,
)
def withdraw_my_resignation(
    resignation_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    resignation = get_resignation_by_id(db, resignation_id)

    if current_user.employee_id != resignation.employee_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not allowed to withdraw this resignation.",
        )

    return withdraw_resignation(
        db=db,
        resignation_id=resignation_id,
    )


# Admin adds exit interview feedback
@router.patch(
    "/{resignation_id}/exit-interview",
    response_model=ResignationResponse,
)
def add_exit_interview_feedback(
    resignation_id: int,
    feedback_data: ExitInterviewUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(require_admin),
):
    return update_exit_interview_feedback(
        db=db,
        resignation_id=resignation_id,
        feedback=feedback_data.exit_interview_feedback,
    )
