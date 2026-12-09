# FastAPI is the class that creates the application object.
from fastapi import FastAPI

# Importing the models package registers every table with Base.metadata.
# "noqa: F401" tells linters "this import is needed for its side effect,
# do not warn that the name is never used".
import app.models  # noqa: F401
# Settings (app name, database URL).
from app.core.config import settings
# Base knows all tables; engine knows how to reach the database.
from app.database.base import Base
from app.database.connection import engine
# The car endpoints, renamed to "car_router" to avoid a name clash.
from app.routes.car_routes import router as car_router
# The customer endpoints (POST/GET/PUT/DELETE /users).
from app.routes.user_routes import router as user_router
# The booking endpoints (POST/GET/PUT/DELETE /reservations).
from app.routes.reservation_routes import router as reservation_router

# Create the tables if they do not exist yet.
# create_all() never deletes or changes existing tables, so it is safe to run
# on every start. For real schema changes later you would add migrations.
Base.metadata.create_all(bind=engine)

# Create the application object. These values show up in /docs.
app = FastAPI(
    title=settings.APP_NAME,
    description=(
        "Simple CRUD example for the Drive Ease car rental system. "
        "Cars are the fleet, users are the customers, and a reservation "
        "links the two with a start date, an end date and a total price."
    ),
    version="1.0.0",
)

# Connect the car endpoints (/cars, /cars/{id}) to the application.
app.include_router(car_router)
# Connect the customer endpoints (/users, /users/{id}).
app.include_router(user_router)
# Connect the reservation endpoints (/reservations, /reservations/{id}).
app.include_router(reservation_router)


# A tiny endpoint to check that the server is alive: GET /
@app.get("/", tags=["Health"], summary="Check that the API is running")
def read_root() -> dict[str, str]:
    # FastAPI turns this dictionary into a JSON response automatically.
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "docs": "Open http://127.0.0.1:8000/docs to try the endpoints",
    }
