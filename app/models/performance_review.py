from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    Date,
    DateTime,
    ForeignKey,
    Numeric
)
from sqlalchemy.sql import func

from app.database import Base


class PerformanceReview(Base):
    __tablename__ = "performance_reviews"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    employee_id = Column(
        Integer,
        ForeignKey("employees.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    reviewer_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False,
        index=True
    )

    review_period = Column(
        String(100),
        nullable=False
    )

    rating = Column(
        Numeric(3, 2),
        nullable=False
    )

    feedback = Column(
        Text,
        nullable=False
    )

    goals = Column(
        Text,
        nullable=True
    )

    review_date = Column(
        Date,
        nullable=False
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    updated_at = Column(
        DateTime(timezone=True),
        onupdate=func.now(),
        nullable=True
    )
