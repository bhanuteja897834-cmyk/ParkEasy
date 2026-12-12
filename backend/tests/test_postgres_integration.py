from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from threading import Barrier
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, delete, func, or_, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.main import app
from app.db.database import engine as application_engine
from app.db.database import get_db
from app.core.security import create_access_token
from app.models import (
    User,
    ParkingLot,
    ParkingSlot,
    Booking,
    WaitingList,
)
from app.schemas.booking import BookingCreate
from app.schemas.waiting_list import WaitingListCreate
from app.services.booking_service import create_booking, cancel_booking
from app.services.waiting_list_service import (
    create_waiting_list_entry,
    expire_waiting_list_entries,
)


TEST_DATABASE = "parkeasy_test"


@pytest.fixture(scope="session")
def pg_engine():
    # Never allow this test suite to connect to the production/development DB.
    test_url = application_engine.url.set(database=TEST_DATABASE)

    assert test_url.database == TEST_DATABASE

    test_engine = create_engine(
        test_url,
        pool_pre_ping=True,
        pool_size=5,
        max_overflow=5,
    )

    with test_engine.connect() as conn:
        database_name = conn.execute(
            text("SELECT current_database()")
        ).scalar_one()

        assert database_name == TEST_DATABASE

        extension = conn.execute(text("""
            SELECT EXISTS (
                SELECT 1 FROM pg_extension
                WHERE extname = 'btree_gist'
            )
        """)).scalar_one()

        assert extension, "btree_gist is not installed"

        overlap_constraint = conn.execute(text("""
            SELECT EXISTS (
                SELECT 1 FROM pg_constraint
                WHERE conrelid = 'bookings'::regclass
                AND conname = 'no_overlapping_confirmed_bookings'
            )
        """)).scalar_one()

        assert overlap_constraint, (
            "Booking overlap exclusion constraint is missing"
        )

        waiting_constraint = conn.execute(text("""
            SELECT pg_get_constraintdef(oid)
            FROM pg_constraint
            WHERE conrelid = 'waiting_list'::regclass
            AND conname = 'waiting_list_status_check'
        """)).scalar_one()

        assert "expired" in waiting_constraint.lower()

    yield test_engine
    test_engine.dispose()


@pytest.fixture
def seeded_db(pg_engine):
    session = Session(pg_engine)

    suffix = uuid4().hex

    user_one = User(
        name="Integration User One",
        email=f"integration-one-{suffix}@example.com",
        password_hash="integration-test-hash",
        role="user",
    )

    user_two = User(
        name="Integration User Two",
        email=f"integration-two-{suffix}@example.com",
        password_hash="integration-test-hash",
        role="user",
    )

    lot = ParkingLot(
        name=f"Integration Lot {suffix}",
        address="Dhanbad, Jharkhand",
        hourly_rate=Decimal("30.00"),
    )

    session.add_all([user_one, user_two, lot])
    session.flush()

    slot = ParkingSlot(
        lot_id=lot.id,
        slot_number="A1",
        slot_type="standard",
    )

    session.add(slot)
    session.commit()

    ids = {
        "user_one": user_one.id,
        "user_two": user_two.id,
        "lot": lot.id,
        "slot": slot.id,
    }

    try:
        yield session, ids
    finally:
        session.rollback()
        session.close()

        # Remove only the records created by this test.
        with Session(pg_engine) as cleanup:
            cleanup.execute(
                delete(WaitingList).where(
                    or_(
                        WaitingList.user_id.in_(
                            [ids["user_one"], ids["user_two"]]
                        ),
                        WaitingList.slot_id == ids["slot"],
                    )
                )
            )

            cleanup.execute(
                delete(Booking).where(
                    or_(
                        Booking.user_id.in_(
                            [ids["user_one"], ids["user_two"]]
                        ),
                        Booking.slot_id == ids["slot"],
                    )
                )
            )

            cleanup.execute(
                delete(ParkingSlot).where(
                    ParkingSlot.id == ids["slot"]
                )
            )

            cleanup.execute(
                delete(ParkingLot).where(
                    ParkingLot.id == ids["lot"]
                )
            )

            cleanup.execute(
                delete(User).where(
                    User.id.in_(
                        [ids["user_one"], ids["user_two"]]
                    )
                )
            )

            cleanup.commit()


def future_window():
    start = datetime.now(timezone.utc) + timedelta(days=5)
    end = start + timedelta(hours=2)
    return start, end


def booking_payload(slot_id, start, end):
    return BookingCreate(
        slot_id=slot_id,
        start_time=start,
        end_time=end,
    )


# ==================================================
# DATABASE SCHEMA
# ==================================================

def test_postgres_schema_and_constraints(pg_engine):
    with pg_engine.connect() as conn:
        tables = set(
            conn.execute(text("""
                SELECT tablename
                FROM pg_tables
                WHERE schemaname = 'public'
            """)).scalars().all()
        )

        expected = {
            "users",
            "parking_lots",
            "parking_slots",
            "bookings",
            "waiting_list",
            "navigation_nodes",
            "navigation_edges",
        }

        assert expected.issubset(tables)


# ==================================================
# REAL BOOKING SERVICE / DATABASE TESTS
# ==================================================

def test_postgres_creates_and_persists_booking(seeded_db):
    db, ids = seeded_db
    start, end = future_window()

    booking = create_booking(
        db=db,
        user_id=ids["user_one"],
        booking_data=booking_payload(ids["slot"], start, end),
    )

    assert booking.id is not None
    assert booking.status == "confirmed"

    persisted = db.get(Booking, booking.id)

    assert persisted is not None
    assert persisted.slot_id == ids["slot"]
    assert persisted.user_id == ids["user_one"]


def test_postgres_rejects_overlapping_booking(seeded_db):
    db, ids = seeded_db
    start, end = future_window()

    create_booking(
        db=db,
        user_id=ids["user_one"],
        booking_data=booking_payload(ids["slot"], start, end),
    )

    with pytest.raises(ValueError, match="already booked"):
        create_booking(
            db=db,
            user_id=ids["user_two"],
            booking_data=booking_payload(ids["slot"], start, end),
        )

    db.rollback()

    count = db.scalar(
        select(func.count(Booking.id)).where(
            Booking.slot_id == ids["slot"],
            Booking.status == "confirmed",
        )
    )

    assert count == 1


def test_postgres_allows_adjacent_bookings(seeded_db):
    db, ids = seeded_db
    start, end = future_window()
    second_end = end + timedelta(hours=2)

    first = create_booking(
        db=db,
        user_id=ids["user_one"],
        booking_data=booking_payload(ids["slot"], start, end),
    )

    second = create_booking(
        db=db,
        user_id=ids["user_two"],
        booking_data=booking_payload(ids["slot"], end, second_end),
    )

    assert first.id != second.id
    assert first.end_time == second.start_time
    assert first.status == "confirmed"
    assert second.status == "confirmed"


def test_postgres_exclusion_constraint_rejects_direct_overlap(seeded_db):
    db, ids = seeded_db
    start, end = future_window()

    first = Booking(
        user_id=ids["user_one"],
        slot_id=ids["slot"],
        start_time=start,
        end_time=end,
        status="confirmed",
    )

    db.add(first)
    db.commit()

    # Bypass the service-level conflict check deliberately.
    second = Booking(
        user_id=ids["user_two"],
        slot_id=ids["slot"],
        start_time=start + timedelta(minutes=15),
        end_time=end + timedelta(minutes=15),
        status="confirmed",
    )

    db.add(second)

    with pytest.raises(IntegrityError):
        db.commit()

    db.rollback()

    count = db.scalar(
        select(func.count(Booking.id)).where(
            Booking.slot_id == ids["slot"],
            Booking.status == "confirmed",
        )
    )

    assert count == 1


def test_postgres_cancelled_booking_releases_time_window(seeded_db):
    db, ids = seeded_db
    start, end = future_window()

    first = create_booking(
        db=db,
        user_id=ids["user_one"],
        booking_data=booking_payload(ids["slot"], start, end),
    )

    first.status = "cancelled"
    db.commit()

    second = create_booking(
        db=db,
        user_id=ids["user_two"],
        booking_data=booking_payload(ids["slot"], start, end),
    )

    assert first.status == "cancelled"
    assert second.status == "confirmed"


# ==================================================
# CONCURRENT BOOKING TEST
# ==================================================

def test_postgres_concurrent_requests_cannot_double_book(
    pg_engine,
    seeded_db,
):
    _, ids = seeded_db
    start, end = future_window()

    barrier = Barrier(2)

    def attempt_booking(user_id):
        with Session(pg_engine) as worker_session:
            barrier.wait(timeout=15)

            try:
                booking = create_booking(
                    db=worker_session,
                    user_id=user_id,
                    booking_data=booking_payload(
                        ids["slot"],
                        start,
                        end,
                    ),
                )

                return ("created", booking.id)

            except ValueError as exc:
                worker_session.rollback()
                return ("rejected", str(exc))

            except Exception:
                worker_session.rollback()
                raise

    with ThreadPoolExecutor(max_workers=2) as executor:
        futures = [
            executor.submit(attempt_booking, ids["user_one"]),
            executor.submit(attempt_booking, ids["user_two"]),
        ]

        results = [future.result(timeout=30) for future in futures]

    outcomes = [result[0] for result in results]

    assert outcomes.count("created") == 1
    assert outcomes.count("rejected") == 1

    with Session(pg_engine) as verify_session:
        confirmed_count = verify_session.scalar(
            select(func.count(Booking.id)).where(
                Booking.slot_id == ids["slot"],
                Booking.status == "confirmed",
            )
        )

    assert confirmed_count == 1


# ==================================================
# WAITING-LIST / BOOKING TRANSACTION INTEGRATION
# ==================================================

def test_postgres_cancellation_promotes_waiting_user(seeded_db):
    db, ids = seeded_db
    start, end = future_window()

    original_booking = create_booking(
        db=db,
        user_id=ids["user_one"],
        booking_data=booking_payload(ids["slot"], start, end),
    )

    waiting_entry = create_waiting_list_entry(
        db=db,
        user_id=ids["user_two"],
        entry_data=WaitingListCreate(
            slot_id=ids["slot"],
            start_time=start,
            end_time=end,
        ),
    )

    assert waiting_entry.status == "waiting"

    cancelled_booking = cancel_booking(
        db=db,
        booking_id=original_booking.id,
        user_id=ids["user_one"],
    )

    assert cancelled_booking.status == "cancelled"

    db.expire_all()

    updated_entry = db.get(WaitingList, waiting_entry.id)

    assert updated_entry.status == "notified"

    promoted_booking = db.scalar(
        select(Booking).where(
            Booking.user_id == ids["user_two"],
            Booking.slot_id == ids["slot"],
            Booking.status == "confirmed",
        )
    )

    assert promoted_booking is not None
    assert promoted_booking.start_time == start
    assert promoted_booking.end_time == end


def test_postgres_waiting_list_expired_status_is_persisted(seeded_db):
    db, ids = seeded_db

    now = datetime.now(timezone.utc)

    entry = WaitingList(
        user_id=ids["user_one"],
        slot_id=ids["slot"],
        start_time=now - timedelta(hours=3),
        end_time=now - timedelta(hours=1),
        status="waiting",
    )

    db.add(entry)
    db.commit()
    db.refresh(entry)

    expired_count = expire_waiting_list_entries(
        db=db,
        slot_id=ids["slot"],
    )

    db.commit()
    db.refresh(entry)

    assert expired_count == 1
    assert entry.status == "expired"


# ==================================================
# REAL HTTP API + POSTGRES TEST
# ==================================================

def test_booking_api_creates_booking_in_postgres(pg_engine, seeded_db):
    _, ids = seeded_db

    def override_get_db():
        with Session(pg_engine) as db:
            yield db

    previous_overrides = app.dependency_overrides.copy()
    app.dependency_overrides[get_db] = override_get_db

    start, end = future_window()
    token = create_access_token(subject=ids["user_one"])

    try:
        with TestClient(app) as client:
            response = client.post(
                "/bookings",
                headers={"Authorization": f"Bearer {token}"},
                json={
                    "slot_id": ids["slot"],
                    "start_time": start.isoformat(),
                    "end_time": end.isoformat(),
                },
            )

        assert response.status_code == 201

        data = response.json()
        assert data["user_id"] == ids["user_one"]
        assert data["slot_id"] == ids["slot"]
        assert data["status"] == "confirmed"

        with Session(pg_engine) as verify_session:
            persisted = verify_session.get(Booking, data["id"])

            assert persisted is not None
            assert persisted.status == "confirmed"

    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(previous_overrides)
