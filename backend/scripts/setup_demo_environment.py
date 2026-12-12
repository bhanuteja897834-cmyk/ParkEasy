from pathlib import Path
from decimal import Decimal
import secrets
import sys

from dotenv import dotenv_values
from sqlalchemy import create_engine, select, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

DEMO_DATABASE = "parkeasy_demo"
DEMO_USER_EMAIL = "demo.user@parkeasy.local"
DEMO_ADMIN_EMAIL = "demo.admin@parkeasy.local"

values = dotenv_values(BACKEND / ".env")
configured_url = values.get("DATABASE_URL")

if not configured_url:
    raise SystemExit("DATABASE_URL was not found in backend/.env")

base_url = make_url(configured_url)

if not base_url.database:
    raise SystemExit("The configured PostgreSQL URL has no database name.")

# Connect to the PostgreSQL maintenance database to create the demo DB.
admin_url = base_url.set(database="postgres")
admin_engine = create_engine(
    admin_url,
    isolation_level="AUTOCOMMIT",
    pool_pre_ping=True,
)

try:
    with admin_engine.connect() as connection:
        exists = connection.execute(
            text("SELECT 1 FROM pg_database WHERE datname = :name"),
            {"name": DEMO_DATABASE},
        ).scalar()

        if not exists:
            connection.exec_driver_sql(
                f'CREATE DATABASE "{DEMO_DATABASE}"'
            )
            print("Created isolated database: parkeasy_demo")
        else:
            print("Isolated database already exists: parkeasy_demo")
finally:
    admin_engine.dispose()

# Bind all application models to the new database.
demo_url = base_url.set(database=DEMO_DATABASE)

from app.core.security import hash_password
from app.db.database import Base
from app.models import (
    User,
    ParkingLot,
    ParkingSlot,
    NavigationNode,
    NavigationEdge,
)

demo_engine = create_engine(demo_url, pool_pre_ping=True)
Session = sessionmaker(bind=demo_engine, expire_on_commit=False)

try:
    Base.metadata.create_all(bind=demo_engine)
    print("Created or verified demo database tables.")

    with Session.begin() as db:
        def ensure_account(email, name, role):
            user = db.scalar(
                select(User).where(User.email == email)
            )
            if user is not None:
                if user.role != role:
                    raise RuntimeError(
                        f"Demo account {email} has an unexpected role."
                    )
                print(f"Verified demo {role} account.")
                return user

            user = User(
                name=name,
                email=email,
                password_hash=hash_password(secrets.token_urlsafe(48)),
                role=role,
            )
            db.add(user)
            db.flush()
            print(f"Created demo {role} account.")
            return user

        ensure_account(
            DEMO_USER_EMAIL,
            "ParkEasy Demo User",
            "user",
        )
        ensure_account(
            DEMO_ADMIN_EMAIL,
            "ParkEasy Demo Admin",
            "admin",
        )

        lot = db.scalar(
            select(ParkingLot).where(
                ParkingLot.name == "ParkEasy Demo Central Parking"
            )
        )

        if lot is None:
            lot = ParkingLot(
                name="ParkEasy Demo Central Parking",
                address="Demo Campus, Dhanbad, Jharkhand, India",
                hourly_rate=Decimal("25.00"),
            )
            db.add(lot)
            db.flush()

        existing_slots = set(
            db.scalars(
                select(ParkingSlot.slot_number).where(
                    ParkingSlot.lot_id == lot.id
                )
            ).all()
        )

        demo_slots = [
            ("D-01", "standard"),
            ("D-02", "standard"),
            ("D-03", "compact"),
            ("D-04", "compact"),
            ("D-05", "electric"),
            ("D-06", "electric"),
            ("D-07", "accessible"),
            ("D-08", "standard"),
        ]

        for number, slot_type in demo_slots:
            if number not in existing_slots:
                db.add(
                    ParkingSlot(
                        lot_id=lot.id,
                        slot_number=number,
                        slot_type=slot_type,
                    )
                )

        # Create a small indoor navigation graph if it is not present.
        existing_nodes = db.scalars(
            select(NavigationNode).where(
                NavigationNode.lot_id == lot.id
            )
        ).all()

        if not existing_nodes:
            entrance = NavigationNode(
                lot_id=lot.id,
                name="Demo Entrance",
                node_type="entrance",
            )
            junction = NavigationNode(
                lot_id=lot.id,
                name="Demo Aisle Junction",
                node_type="intersection",
            )
            parking_area = NavigationNode(
                lot_id=lot.id,
                name="Demo Parking Area",
                node_type="parking_area",
            )
            exit_node = NavigationNode(
                lot_id=lot.id,
                name="Demo Exit",
                node_type="exit",
            )

            db.add_all([entrance, junction, parking_area, exit_node])
            db.flush()

            db.add_all([
                NavigationEdge(
                    lot_id=lot.id,
                    source_node_id=entrance.id,
                    destination_node_id=junction.id,
                    distance_meters=Decimal("12.00"),
                    bidirectional=True,
                ),
                NavigationEdge(
                    lot_id=lot.id,
                    source_node_id=junction.id,
                    destination_node_id=parking_area.id,
                    distance_meters=Decimal("8.00"),
                    bidirectional=True,
                ),
                NavigationEdge(
                    lot_id=lot.id,
                    source_node_id=junction.id,
                    destination_node_id=exit_node.id,
                    distance_meters=Decimal("15.00"),
                    bidirectional=True,
                ),
            ])

    print("Demo accounts, parking lot, slots, and navigation data are ready.")

finally:
    demo_engine.dispose()

print("Demo setup completed. Original parkeasy database was not modified.")
