from datetime import datetime
from decimal import Decimal

from sqlalchemy import BigInteger, DateTime, Identity, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


class ParkingLot(Base):
    __tablename__ = "parking_lots"

    id: Mapped[int] = mapped_column(
        BigInteger, Identity(always=True), primary_key=True
    )

    name: Mapped[str] = mapped_column(String(150), nullable=False)

    address: Mapped[str] = mapped_column(Text, nullable=False)

    hourly_rate: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    slots: Mapped[list["ParkingSlot"]] = relationship(
        back_populates="lot",
        cascade="all, delete-orphan",
    )
