from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class HolidayCreate(BaseModel):

    name: str = Field(min_length=2, max_length=150)

    holiday_date: date

    description: str | None = Field(
        default=None,
        max_length=500
    )

    holiday_type: Literal["company", "national"] = "company"


class HolidayUpdate(BaseModel):

    name: str | None = Field(
        default=None,
        min_length=2,
        max_length=150
    )

    holiday_date: date | None = None

    description: str | None = Field(
        default=None,
        max_length=500
    )

    holiday_type: Literal["company", "national"] | None = None

    is_active: bool | None = None


class HolidayResponse(BaseModel):

    id: int
    name: str
    holiday_date: date
    description: str | None = None
    holiday_type: str
    is_active: bool
    created_at: datetime
    updated_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)
