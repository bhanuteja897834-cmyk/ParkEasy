from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.api.auth import router as auth_router
from app.api.parking_lots import router as parking_lots_router
from app.api.parking_slots import router as parking_slots_router
from app.api.bookings import router as bookings_router
from app.api.waiting_list import router as waiting_list_router
from app.api.recommendations import router as recommendations_router
from app.api.analytics import router as analytics_router
from app.api.demand import router as demand_router
from app.api.navigation import router as navigation_router
from app.api.admin import router as admin_router
from app.db.database import engine
from app.core.config import CORS_ORIGINS


app = FastAPI(
    title="ParkEasy API",
    description="Smart Parking Discovery and Reservation System",
    version="1.0.0",
    swagger_ui_parameters={
        "persistAuthorization": True,
    },
)


# Allow the configured frontend origins to call the API.
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Register API routers
app.include_router(auth_router)
app.include_router(parking_lots_router)
app.include_router(parking_slots_router)
app.include_router(bookings_router)
app.include_router(waiting_list_router)
app.include_router(recommendations_router)
app.include_router(analytics_router)
app.include_router(demand_router)
app.include_router(navigation_router)
app.include_router(admin_router)


@app.get("/")
def root():
    return {
        "message": "Welcome to ParkEasy API"
    }


@app.get("/health")
def health_check():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        return {
            "status": "healthy",
            "database": "connected",
        }

    except Exception:
        raise HTTPException(
            status_code=503,
            detail="Database connection failed",
        )
