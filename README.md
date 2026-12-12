# ParkEasy – Smart Parking Discovery and Concurrent Reservation System

ParkEasy is a full-stack smart parking platform designed to help users discover parking spaces, make reservations, join waiting lists, and navigate parking facilities.

The backend uses FastAPI and PostgreSQL. The frontend uses React and Vite.

## Features

- User registration, login and JWT authentication.
- Role-based access for users and administrators.
- Parking lot and parking slot management.
- Time-based parking reservations and cancellation.
- Waiting-list management with FIFO promotion.
- Available parking slot recommendations.
- Reservation-based occupancy analytics.
- Peak-hour demand ranking.
- Indoor parking navigation with route calculation.
- Admin dashboard statistics.

## Technology Stack

### Backend
- Python
- FastAPI
- SQLAlchemy
- PostgreSQL
- Psycopg 3
- Pydantic
- JWT authentication
- Argon2 password hashing

### Frontend
- React 19
- Vite 8
- Tailwind CSS 4
- React Router
- Axios
- Lucide React

### Testing
- Pytest
- FastAPI TestClient
- PostgreSQL integration tests

## Data Structures and Algorithms

ParkEasy incorporates custom implementations of:

| Data structure / Algorithm | Application |
|---|---|
| FIFO Queue | Waiting-list promotion |
| Min Heap | Slot recommendation |
| Hash Map | Efficient lookup |
| Segment Tree | Occupancy range queries |
| Merge Sort | Peak-hour ranking |
| Quick Sort | Alternative demand ranking |
| BFS | Fewest-hop navigation |
| Dijkstra | Shortest-distance navigation |

## Project Structure

```text
ParkEasy/
├── backend/
│   ├── app/
│   │   ├── algorithms/
│   │   ├── api/
│   │   ├── core/
│   │   ├── db/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── services/
│   │   └── main.py
│   ├── tests/
│   ├── requirements.txt
│   ├── requirements-dev.txt
│   └── .env.example
│
├── frontend/
│   ├── src/
│   ├── public/
│   ├── package.json
│   └── vite.config.js
│
└── README.md
```

## Backend Setup

### 1. Create and activate a virtual environment

From the backend directory:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

### 2. Install dependencies

```powershell
python -m pip install -r requirements-dev.txt
```

### 3. Configure environment variables

```powershell
Copy-Item .env.example .env
```

Update `.env` with your PostgreSQL credentials and a secure secret key.

### 4. Configure PostgreSQL

Create a PostgreSQL database named `parkeasy`.

Enable the required extension:

```sql
CREATE EXTENSION IF NOT EXISTS btree_gist;
```

Create the application tables:

```powershell
python -c "import app.models; from app.db.database import Base, engine; Base.metadata.create_all(engine)"
```

For a fresh database, add the booking overlap constraint:

```sql
ALTER TABLE bookings
ADD CONSTRAINT no_overlapping_confirmed_bookings
EXCLUDE USING gist (
    slot_id WITH =,
    tstzrange(start_time, end_time, '[)') WITH &&
)
WHERE (status = 'confirmed');
```

This constraint prevents overlapping confirmed reservations for the same parking slot while allowing adjacent reservations.

Do not run the final `ALTER TABLE` command again if this constraint already exists.

### 5. Start the backend

```powershell
uvicorn app.main:app --reload
```

API base URL:

```text
http://127.0.0.1:8000
```

Interactive API documentation:

```text
http://127.0.0.1:8000/docs
```

## Frontend Setup

From the frontend directory:

```powershell
npm install
npm run dev
```

Build the frontend:

```powershell
npm run build
```

## Running Tests

From the backend directory:

Run all tests:

```powershell
python -m pytest -v
```

Run the complete suite in compact mode:

```powershell
python -m pytest -q
```

Run PostgreSQL integration tests:

```powershell
python -m pytest tests/test_postgres_integration.py -v
```

The PostgreSQL integration suite uses a separate `parkeasy_test` database. Prepare that database with the application tables, `btree_gist` extension and booking overlap exclusion constraint before running integration tests.

## Booking Concurrency

Bookings use database transactions and parking-slot row locks. PostgreSQL additionally enforces a GiST exclusion constraint on confirmed booking time ranges.

The interval convention is half-open: `[start_time, end_time)`. Therefore, one booking can end at the exact time another begins.

## Project Status

Backend implementation and the current automated test suite are complete.

Frontend development and deployment preparation are the next stages.

---

ParkEasy – Smart Parking Discovery and Concurrent Reservation System.
