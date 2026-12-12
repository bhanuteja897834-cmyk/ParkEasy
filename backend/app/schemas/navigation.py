from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


NavigationNodeType = Literal[
    "entrance",
    "intersection",
    "parking_area",
    "exit",
    "elevator",
]

RouteStrategy = Literal[
    "fewest_hops",
    "shortest_distance",
]


class NavigationNodeCreate(BaseModel):
    lot_id: int = Field(gt=0)
    name: str = Field(min_length=1, max_length=100)
    node_type: NavigationNodeType = "intersection"


class NavigationNodeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    lot_id: int
    name: str
    node_type: NavigationNodeType
    created_at: datetime


class NavigationEdgeCreate(BaseModel):
    lot_id: int = Field(gt=0)
    source_node_id: int = Field(gt=0)
    destination_node_id: int = Field(gt=0)
    distance_meters: Decimal = Field(
        gt=0,
        max_digits=10,
        decimal_places=2,
    )
    bidirectional: bool = True

    @model_validator(mode="after")
    def validate_nodes(self):
        if self.source_node_id == self.destination_node_id:
            raise ValueError("Source and destination cannot be the same")

        return self


class NavigationEdgeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    lot_id: int
    source_node_id: int
    destination_node_id: int
    distance_meters: Decimal
    bidirectional: bool
    created_at: datetime


class NavigationRouteRequest(BaseModel):
    lot_id: int = Field(gt=0)
    source_node_id: int = Field(gt=0)
    destination_node_id: int = Field(gt=0)
    strategy: RouteStrategy = "shortest_distance"


class NavigationRouteResponse(BaseModel):
    lot_id: int
    strategy: RouteStrategy
    path: list[int]
    total_distance: float | None
