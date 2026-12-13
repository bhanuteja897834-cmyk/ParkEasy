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

- **Frontend:** HTML5, React, Vite, Tailwind CSS
- **Backend:** Python, FastAPI, SQLAlchemy
- **Database:** PostgreSQL, Neon
- **Authentication:** JWT, Argon2
- **Deployment:** Vercel, Render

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
