from datetime import date, datetime
from decimal import Decimal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field
)


class PerformanceReviewCreate(BaseModel):
    employee_id: int = Field(gt=0)
    review_period: str = Field(
        min_length=1,
        max_length=100
    )
    rating: Decimal = Field(
        ge=1,
        le=5,
        decimal_places=2
    )
    feedback: str = Field(
        min_length=1
    )
    goals: str | None = None
    review_date: date


class PerformanceReviewUpdate(BaseModel):
    review_period: str | None = Field(
        default=None,
        min_length=1,
        max_length=100
    )
    rating: Decimal | None = Field(
        default=None,
        ge=1,
        le=5,
        decimal_places=2
    )
    feedback: str | None = Field(
        default=None,
        min_length=1
    )
    goals: str | None = None
    review_date: date | None = None


class PerformanceReviewResponse(BaseModel):
    id: int
    employee_id: int
    reviewer_id: int
    review_period: str
    rating: Decimal
    feedback: str
    goals: str | None
    review_date: date
    created_at: datetime
    updated_at: datetime | None

    model_config = ConfigDict(
        from_attributes=True
    )
