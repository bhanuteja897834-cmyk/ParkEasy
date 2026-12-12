from datetime import datetime

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Identity,
    String,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


class WaitingList(Base):
    __tablename__ = "waiting_list"

    __table_args__ = (
        CheckConstraint(
            "status IN ('waiting', 'notified', 'cancelled', 'expired')",
            name="waiting_list_status_check",
        ),
        CheckConstraint(
            "end_time > start_time",
            name="waiting_list_time_check",
        ),
    )

    id: Mapped[int] = mapped_column(
        BigInteger,
        Identity(always=True),
        primary_key=True,
    )

    user_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("users.id"),
        nullable=False,
    )

    slot_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("parking_slots.id"),
        nullable=False,
    )

    start_time: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )

    end_time: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="waiting",
    )

    user: Mapped["User"] = relationship(
        back_populates="waiting_list_entries"
    )

    slot: Mapped["ParkingSlot"] = relationship(
        back_populates="waiting_list_entries"
    )
