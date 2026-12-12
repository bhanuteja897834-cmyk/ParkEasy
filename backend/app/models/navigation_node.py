from datetime import datetime

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Identity,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.database import Base


class NavigationNode(Base):
    __tablename__ = "navigation_nodes"

    __table_args__ = (
        CheckConstraint(
            "node_type IN ('entrance', 'intersection', 'parking_area', 'exit', 'elevator')",
            name="navigation_nodes_node_type_check",
        ),
        UniqueConstraint("lot_id", "name"),
        UniqueConstraint("id", "lot_id"),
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

    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    node_type: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="intersection",
        server_default="intersection",
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
