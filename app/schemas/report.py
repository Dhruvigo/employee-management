from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict


class ReportBase(BaseModel):
    report_name: str
    report_type: str
    description: Optional[str] = None
    file_format: Optional[str] = None


class ReportCreate(ReportBase):
    pass


class ReportResponse(ReportBase):
    id: int
    file_path: Optional[str] = None
    status: str
    generated_by: Optional[int] = None
    generated_at: datetime

    model_config = ConfigDict(from_attributes=True)
