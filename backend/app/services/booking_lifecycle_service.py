from datetime import datetime, timezone

from sqlalchemy import update
from sqlalchemy.orm import Session

from app.models import Booking


def complete_expired_bookings(
    db: Session,
    user_id: int | None = None,
) -> int:
    """
    Mark bookings as completed when their end time has passed.

    The caller is responsible for committing the transaction.
    """

    now = datetime.now(timezone.utc)

    statement = (
        update(Booking)
        .where(
            Booking.status == "confirmed",
            Booking.end_time <= now,
        )
        .values(status="completed")
    )

    if user_id is not None:
        statement = statement.where(
            Booking.user_id == user_id
        )

    result = db.execute(statement)

    return result.rowcount or 0
