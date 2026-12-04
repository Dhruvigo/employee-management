from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.models.performance_review import PerformanceReview
from app.schemas.performance_review import (
    PerformanceReviewCreate,
    PerformanceReviewUpdate,
)


def create_performance_review(
    db: Session,
    review_data: PerformanceReviewCreate,
    reviewer_id: int,
):
    # Check if employee already has a review for the same period
    existing_review = (
        db.query(PerformanceReview)
        .filter(
            PerformanceReview.employee_id == review_data.employee_id,
            PerformanceReview.review_period == review_data.review_period,
        )
        .first()
    )

    if existing_review:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Performance review already exists for this employee and review period.",
        )

    review = PerformanceReview(
        employee_id=review_data.employee_id,
        reviewer_id=reviewer_id,
        review_period=review_data.review_period,
        rating=review_data.rating,
        feedback=review_data.feedback,
        goals=review_data.goals,
        review_date=review_data.review_date,
    )

    db.add(review)
    db.commit()
    db.refresh(review)

    return review


def get_performance_review_by_id(
    db: Session,
    review_id: int,
):
    review = (
        db.query(PerformanceReview)
        .filter(PerformanceReview.id == review_id)
        .first()
    )

    if not review:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Performance review not found.",
        )

    return review


def get_employee_performance_reviews(
    db: Session,
    employee_id: int,
):
    return (
        db.query(PerformanceReview)
        .filter(PerformanceReview.employee_id == employee_id)
        .order_by(PerformanceReview.review_date.desc())
        .all()
    )


def update_performance_review(
    db: Session,
    review_id: int,
    review_data: PerformanceReviewUpdate,
):
    review = get_performance_review_by_id(db, review_id)

    update_data = review_data.model_dump(exclude_unset=True)

    # Prevent duplicate review periods during update
    if "review_period" in update_data:
        duplicate = (
            db.query(PerformanceReview)
            .filter(
                PerformanceReview.employee_id == review.employee_id,
                PerformanceReview.review_period == update_data["review_period"],
                PerformanceReview.id != review_id,
            )
            .first()
        )

        if duplicate:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Another performance review already exists for this employee and review period.",
            )

    for field, value in update_data.items():
        setattr(review, field, value)

    db.commit()
    db.refresh(review)

    return review


def delete_performance_review(
    db: Session,
    review_id: int,
):
    review = get_performance_review_by_id(db, review_id)

    db.delete(review)
    db.commit()

    return {"message": "Performance review deleted successfully"}
