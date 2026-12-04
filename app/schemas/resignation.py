from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator


class ResignationCreate(BaseModel):
    resignation_date: date
    last_working_day: date
    reason: str = Field(min_length=3)

    @model_validator(mode="after")
    def validate_dates(self):
        if self.last_working_day < self.resignation_date:
            raise ValueError(
                "Last working day cannot be before resignation date."
            )
        return self


class ResignationUpdate(BaseModel):
    resignation_date: date | None = None
    last_working_day: date | None = None
    reason: str | None = Field(default=None, min_length=3)

    @model_validator(mode="after")
    def validate_dates(self):
        if (
            self.last_working_day is not None
            and self.last_working_day < self.resignation_date
        ):
            raise ValueError(
                "Last working day cannot be before resignation date."
            )
        return self


class ResignationDecision(BaseModel):
    status: str = Field(pattern="^(approved|rejected)$")
    admin_comments: str | None = None


class ExitInterviewUpdate(BaseModel):
    exit_interview_feedback: str = Field(min_length=3)


class ResignationResponse(BaseModel):
    id: int
    employee_id: int
    approved_by: int | None
    resignation_date: date
    last_working_day: date
    reason: str
    status: str
    admin_comments: str | None
    exit_interview_feedback: str | None
    created_at: datetime
    updated_at: datetime | None

    model_config = ConfigDict(from_attributes=True)
