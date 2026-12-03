from sqlalchemy import (
    Column,
    Integer,
    String,
    Date,
    Boolean,
    DateTime,
    UniqueConstraint
)
from sqlalchemy.sql import func

from app.database import Base


class Holiday(Base):
    __tablename__ = "holidays"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    name = Column(
        String(150),
        nullable=False
    )

    holiday_date = Column(
        Date,
        nullable=False,
        index=True
    )

    description = Column(
        String(500),
        nullable=True
    )

    holiday_type = Column(
        String(30),
        nullable=False,
        default="company"
    )

    is_active = Column(
        Boolean,
        default=True,
        nullable=False
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    updated_at = Column(
        DateTime(timezone=True),
        onupdate=func.now()
    )

    __table_args__ = (
        UniqueConstraint(
            "holiday_date",
            name="uq_holiday_date"
        ),
    )
