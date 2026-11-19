from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class PayrollBase(BaseModel):
    employee_id: int = Field(..., gt=0)

    month: int = Field(..., ge=1, le=12)
    year: int = Field(..., ge=2000, le=2100)

    basic_salary: Decimal = Field(
        ...,
        ge=0,
        decimal_places=2
    )

    allowances: Decimal = Field(
        default=Decimal("0.00"),
        ge=0,
        decimal_places=2
    )

    deductions: Decimal = Field(
        default=Decimal("0.00"),
        ge=0,
        decimal_places=2
    )


class PayrollCreate(PayrollBase):
    pass


class PayrollUpdate(BaseModel):
    basic_salary: Decimal | None = Field(
        default=None,
        ge=0,
        decimal_places=2
    )

    allowances: Decimal | None = Field(
        default=None,
        ge=0,
        decimal_places=2
    )

    deductions: Decimal | None = Field(
        default=None,
        ge=0,
        decimal_places=2
    )


class PayrollStatusUpdate(BaseModel):
    status: str = Field(
        ...,
        pattern="^(approved|rejected)$"
    )


class PayrollResponse(BaseModel):
    id: int
    employee_id: int

    month: int
    year: int

    basic_salary: Decimal
    allowances: Decimal
    deductions: Decimal
    net_salary: Decimal

    status: str

    approved_by: int | None = None
    approved_at: datetime | None = None
    paid_at: datetime | None = None

    created_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)
