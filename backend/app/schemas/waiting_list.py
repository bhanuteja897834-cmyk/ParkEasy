from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


WaitingListStatus = Literal[
    "waiting",
    "notified",
    "cancelled",
    "expired",
]


class WaitingListCreate(BaseModel):
    slot_id: int = Field(gt=0)
    start_time: datetime
    end_time: datetime

    @model_validator(mode="after")
    def validate_time_range(self):
        if self.start_time.tzinfo is None or self.start_time.utcoffset() is None:
            raise ValueError("Start time must include timezone information")

        if self.end_time.tzinfo is None or self.end_time.utcoffset() is None:
            raise ValueError("End time must include timezone information")

        if self.end_time <= self.start_time:
            raise ValueError("End time must be after start time")

        return self


class WaitingListResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    slot_id: int
    start_time: datetime
    end_time: datetime
    created_at: datetime
    status: WaitingListStatus
