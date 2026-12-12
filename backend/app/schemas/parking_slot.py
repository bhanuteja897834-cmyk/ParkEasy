from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


SlotType = Literal["standard", "compact", "accessible", "electric"]


class ParkingSlotCreate(BaseModel):
    lot_id: int = Field(gt=0)
    slot_number: str = Field(min_length=1, max_length=20)
    slot_type: SlotType = "standard"


class ParkingSlotUpdate(BaseModel):
    slot_number: str | None = Field(
        default=None, min_length=1, max_length=20
    )
    slot_type: SlotType | None = None


class ParkingSlotResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    lot_id: int
    slot_number: str
    slot_type: SlotType
    created_at: datetime
