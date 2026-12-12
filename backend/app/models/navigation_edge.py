from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Identity,
    Numeric,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.database import Base


class NavigationEdge(Base):
    __tablename__ = "navigation_edges"

    __table_args__ = (
        CheckConstraint(
            "source_node_id <> destination_node_id",
            name="navigation_edges_check",
        ),
        CheckConstraint(
            "distance_meters > 0",
            name="navigation_edges_distance_meters_check",
        ),
        ForeignKeyConstraint(
            ["source_node_id", "lot_id"],
            ["navigation_nodes.id", "navigation_nodes.lot_id"],
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["destination_node_id", "lot_id"],
            ["navigation_nodes.id", "navigation_nodes.lot_id"],
            ondelete="CASCADE",
        ),
        UniqueConstraint(
            "lot_id",
            "source_node_id",
            "destination_node_id",
        ),
    )

    id: Mapped[int] = mapped_column(
        BigInteger,
        Identity(always=True),
        primary_key=True,
    )

    lot_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("parking_lots.id", ondelete="CASCADE"),
        nullable=False,
    )

    source_node_id: Mapped[int] = mapped_column(
        BigInteger,
        nullable=False,
    )

    destination_node_id: Mapped[int] = mapped_column(
        BigInteger,
        nullable=False,
    )

    distance_meters: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        nullable=False,
    )

    bidirectional: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default="true",
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
