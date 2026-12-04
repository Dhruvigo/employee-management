from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field, ConfigDict, model_validator


class EmployeeSalaryCreate(BaseModel):
    employee_id: int = Field(..., gt=0)
    salary_structure_id: int = Field(..., gt=0)

    effective_from: date
    effective_to: date | None = None

    # Optional overrides. If omitted, values are copied from salary structure.
    basic_salary: Decimal | None = Field(default=None, gt=0)
    hra: Decimal | None = Field(default=None, ge=0)
    da: Decimal | None = Field(default=None, ge=0)
    ta: Decimal | None = Field(default=None, ge=0)
    other_allowances: Decimal | None = Field(default=None, ge=0)

    pf_deduction: Decimal | None = Field(default=None, ge=0)
    professional_tax: Decimal | None = Field(default=None, ge=0)
    other_deductions: Decimal | None = Field(default=None, ge=0)

    @model_validator(mode="after")
    def validate_dates(self):
        if (
            self.effective_to is not None
            and self.effective_to < self.effective_from
        ):
            raise ValueError(
                "effective_to must be greater than or equal to effective_from"
            )
        return self


class EmployeeSalaryUpdate(BaseModel):
    salary_structure_id: int | None = Field(default=None, gt=0)

    basic_salary: Decimal | None = Field(default=None, gt=0)
    hra: Decimal | None = Field(default=None, ge=0)
    da: Decimal | None = Field(default=None, ge=0)
    ta: Decimal | None = Field(default=None, ge=0)
    other_allowances: Decimal | None = Field(default=None, ge=0)

    pf_deduction: Decimal | None = Field(default=None, ge=0)
    professional_tax: Decimal | None = Field(default=None, ge=0)
    other_deductions: Decimal | None = Field(default=None, ge=0)

    effective_from: date | None = None
    effective_to: date | None = None
    is_active: bool | None = None


class EmployeeSalaryResponse(BaseModel):
    id: int
    employee_id: int
    salary_structure_id: int

    basic_salary: Decimal
    hra: Decimal
    da: Decimal
    ta: Decimal
    other_allowances: Decimal

    pf_deduction: Decimal
    professional_tax: Decimal
    other_deductions: Decimal

    effective_from: date
    effective_to: date | None
    is_active: bool

    model_config = ConfigDict(from_attributes=True)
