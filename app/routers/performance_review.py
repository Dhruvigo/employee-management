from fastapi import APIRouter, Depends, status, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy.inspection import inspect as sqlalchemy_inspect
from datetime import date, datetime
from decimal import Decimal

from app.database import get_db
from app.core.dependencies import get_current_user, require_admin

from app.schemas.performance_review import (
    PerformanceReviewCreate,
    PerformanceReviewUpdate,
    PerformanceReviewResponse,
)

from app.services.performance_review import (
    create_performance_review,
    get_performance_review_by_id,
    get_employee_performance_reviews,
    update_performance_review,
    delete_performance_review,
)

from app.services.audit_log import create_audit_log

router = APIRouter(
    prefix="/api/performance-reviews",
    tags=["Performance Reviews"],
)


# Convert SQLAlchemy model values into JSON-safe values
def get_review_values(review):
    if review is None:
        return None

    values = {}
    mapper = sqlalchemy_inspect(review.__class__)

    for column in mapper.column_attrs:
        value = getattr(review, column.key, None)

        if isinstance(value, (datetime, date)):
            value = value.isoformat()
        elif isinstance(value, Decimal):
            value = str(value)

        values[column.key] = value

    return values


# Create Performance Review (Admin only)
@router.post(
    "/",
    response_model=PerformanceReviewResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_review(
    review_data: PerformanceReviewCreate,
    db: Session = Depends(get_db),
    current_user=Depends(require_admin),
):
    review = create_performance_review(
        db=db,
        review_data=review_data,
        reviewer_id=current_user.id,
    )

    create_audit_log(
        db=db,
        user_id=current_user.id,
        action="CREATE",
        entity="PerformanceReview",
        entity_id=review.id,
        description="Admin created a performance review.",
        old_values=None,
        new_values=get_review_values(review),
    )

    return review


# Get Performance Review by ID (Authenticated)
# Admin can view any review.
# Employees can only view their own review.
@router.get(
    "/{review_id}",
    response_model=PerformanceReviewResponse,
)
def get_review(
    review_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    review = get_performance_review_by_id(
        db=db,
        review_id=review_id,
    )

    if (
        current_user.role != "admin"
        and current_user.employee_id != review.employee_id
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not allowed to view this performance review.",
        )

    return review


# Get All Reviews for an Employee (Authenticated)
# Employees can only view their own reviews.
# Admins can view reviews of any employee.
@router.get(
    "/employee/{employee_id}",
    response_model=list[PerformanceReviewResponse],
)
def get_employee_reviews(
    employee_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    if (
        current_user.role != "admin"
        and current_user.employee_id != employee_id
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not allowed to view these performance reviews.",
        )

    return get_employee_performance_reviews(
        db=db,
        employee_id=employee_id,
    )


# Update Performance Review (Admin only)
@router.put(
    "/{review_id}",
    response_model=PerformanceReviewResponse,
)
def update_review(
    review_id: int,
    review_data: PerformanceReviewUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(require_admin),
):
    review = get_performance_review_by_id(
        db=db,
        review_id=review_id,
    )

    old_values = get_review_values(review)

    updated_review = update_performance_review(
        db=db,
        review_id=review_id,
        review_data=review_data,
    )

    create_audit_log(
        db=db,
        user_id=current_user.id,
        action="UPDATE",
        entity="PerformanceReview",
        entity_id=review_id,
        description="Admin updated a performance review.",
        old_values=old_values,
        new_values=get_review_values(updated_review),
    )

    return updated_review


# Delete Performance Review (Admin only)
@router.delete(
    "/{review_id}",
    status_code=status.HTTP_200_OK,
)
def delete_review(
    review_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(require_admin),
):
    review = get_performance_review_by_id(
        db=db,
        review_id=review_id,
    )

    old_values = get_review_values(review)

    result = delete_performance_review(
        db=db,
        review_id=review_id,
    )

    create_audit_log(
        db=db,
        user_id=current_user.id,
        action="DELETE",
        entity="PerformanceReview",
        entity_id=review_id,
        description="Admin deleted a performance review.",
        old_values=old_values,
        new_values=None,
    )

    return result
