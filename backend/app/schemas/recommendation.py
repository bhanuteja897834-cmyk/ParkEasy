from decimal import Decimal

from pydantic import BaseModel, ConfigDict


class SlotRecommendationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    slot_id: int
    lot_id: int
    slot_number: str
    slot_type: str
    hourly_rate: Decimal
