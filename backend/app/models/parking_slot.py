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
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


class ParkingSlot(Base):
    __tablename__ = "parking_slots"

    __table_args__ = (
        UniqueConstraint("lot_id", "slot_number"),
        CheckConstraint(
            "slot_type IN ('standard', 'compact', 'accessible', 'electric')",
            name="parking_slots_slot_type_check",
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

    slot_number: Mapped[str] = mapped_column(
        String(20), nullable=False
    )

    slot_type: Mapped[str] = mapped_column(
        String(30), nullable=False, default="standard"
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    lot: Mapped["ParkingLot"] = relationship(
        back_populates="slots"
    )

    bookings: Mapped[list["Booking"]] = relationship(
        back_populates="slot"
    )

    waiting_list_entries: Mapped[list["WaitingList"]] = relationship(
        back_populates="slot"
    )
