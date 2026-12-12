# ParkEasy

## Live Demonstration

**Application links**

- **Frontend:** [https://parkeasy-two.vercel.app](https://parkeasy-two.vercel.app)
- **Backend API:** [https://parkeasy-api-t0av.onrender.com](https://parkeasy-api-t0av.onrender.com)
- **API documentation:** [https://parkeasy-api-t0av.onrender.com/docs](https://parkeasy-api-t0av.onrender.com/docs)

ParkEasy provides two demonstration roles that can be launched from the Live Demonstration section on the website:

- **Demo User:** Explore parking locations, reservations, and the user dashboard.
- **Demo Admin:** Explore the administration dashboard and parking management features.

Demo accounts use a separate database and are isolated from production data.

## About

ParkEasy is a smart parking management platform that helps users find parking spaces, reserve slots, and manage bookings. It also provides administrators with tools to manage parking facilities and monitor platform activity.

## Features

- User registration and authentication.
- Separate user and administrator login.
- Browse parking locations and available slots.
- Time-based parking reservations.
- Prevention of overlapping bookings.
- Booking cancellation and waiting-list management.
- Indoor parking navigation.
- Admin dashboard and platform analytics.
- Separate demonstration environment.

## Tech Stack

- **Frontend:** React, Vite, Tailwind CSS
- **Backend:** Python, FastAPI, SQLAlchemy
- **Database:** PostgreSQL, Neon
- **Authentication:** JWT, Argon2
- **Deployment:** Vercel, Render

## Run Locally

### Backend

From the `backend` directory, activate your virtual environment, install the backend dependencies, configure the required environment variables, and start the API:

```bash
uvicorn app.main:app --reload
```

The backend runs at `http://127.0.0.1:8000` by default.

### Frontend

From the `frontend` directory, install dependencies and start the development server:

```bash
npm install
npm run dev
```

The frontend runs at `http://localhost:5173` by default. Set `VITE_API_BASE_URL` to your backend URL in the frontend environment.

## Project Structure

```text
ParkEasy/
├── backend/
│   ├── app/
│   └── scripts/
├── frontend/
│   ├── src/
│   └── vercel.json
└── README.md
```

## Author

Developed as a full-stack project focused on backend development, database design, authentication, and reservation management.
