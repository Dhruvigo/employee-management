from pydantic import BaseModel, Field, ConfigDict
from decimal import Decimal


class SalaryStructureBase(BaseModel):
    name: str = Field(..., min_length=3, max_length=100)
    description: str | None = Field(default=None, max_length=255)

    basic_salary: Decimal = Field(..., gt=0)
    hra: Decimal = Field(default=Decimal("0.00"), ge=0)
    da: Decimal = Field(default=Decimal("0.00"), ge=0)
    ta: Decimal = Field(default=Decimal("0.00"), ge=0)
    other_allowances: Decimal = Field(default=Decimal("0.00"), ge=0)

    pf_deduction: Decimal = Field(default=Decimal("0.00"), ge=0)
    professional_tax: Decimal = Field(default=Decimal("0.00"), ge=0)
    other_deductions: Decimal = Field(default=Decimal("0.00"), ge=0)


class SalaryStructureCreate(SalaryStructureBase):
    pass


class SalaryStructureUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=3, max_length=100)
    description: str | None = Field(default=None, max_length=255)

    basic_salary: Decimal | None = Field(default=None, gt=0)
    hra: Decimal | None = Field(default=None, ge=0)
    da: Decimal | None = Field(default=None, ge=0)
    ta: Decimal | None = Field(default=None, ge=0)
    other_allowances: Decimal | None = Field(default=None, ge=0)

    pf_deduction: Decimal | None = Field(default=None, ge=0)
    professional_tax: Decimal | None = Field(default=None, ge=0)
    other_deductions: Decimal | None = Field(default=None, ge=0)

    is_active: bool | None = None


class SalaryStructureResponse(SalaryStructureBase):
    id: int
    is_active: bool

    model_config = ConfigDict(from_attributes=True)
