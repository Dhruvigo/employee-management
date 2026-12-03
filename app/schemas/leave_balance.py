from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class LeaveBalanceCreate(BaseModel):
    employee_id: int = Field(..., gt=0)
    leave_type: str = Field(..., min_length=2, max_length=50)
    year: int = Field(..., ge=2000, le=2100)
    allocated_days: int = Field(..., ge=0)


class LeaveBalanceUpdate(BaseModel):
    allocated_days: int = Field(..., ge=0)


class LeaveBalanceResponse(BaseModel):
    id: int
    employee_id: int
    leave_type: str
    year: int
    allocated_days: int
    used_days: int
    remaining_days: int
    created_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)
