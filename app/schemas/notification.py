from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class NotificationCreate(BaseModel):

    employee_id: int

    title: str = Field(
        min_length=2,
        max_length=150
    )

    message: str = Field(
        min_length=1
    )

    notification_type: Literal[
        "leave",
        "attendance",
        "payroll",
        "holiday",
        "general"
    ]


class NotificationResponse(BaseModel):

    id: int
    employee_id: int
    title: str
    message: str
    notification_type: str
    is_read: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
