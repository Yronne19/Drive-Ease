# Generator is used only for the type hint of the get_db() function below.
from collections.abc import Generator

# create_engine builds the object that knows how to reach the database.
from sqlalchemy import create_engine
# Session is the type of one "conversation" with the database.
from sqlalchemy.orm import Session, sessionmaker

# Our settings object (it contains DATABASE_URL).
from app.core.config import settings

# SQLite only: FastAPI may handle one request on a different thread than the
# one that opened the connection, so we must allow that. Other databases need
# an empty dictionary.
CONNECT_ARGS = (
    {"check_same_thread": False}
    if settings.DATABASE_URL.startswith("sqlite")
    else {}
)

# The engine holds the connection settings. It is created once per process.
engine = create_engine(
    settings.DATABASE_URL,
    connect_args=CONNECT_ARGS,
    pool_pre_ping=True,
)

# sessionmaker is a factory: calling SessionLocal() gives us a new session.
# autoflush=False and autocommit=False keep our data changes explicit.
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


# This function is a FastAPI "dependency". FastAPI calls it for every request
# that asks for a database session (look for "Depends(get_db)" in the routes).
def get_db() -> Generator[Session, None, None]:
    # Open a brand new session for this request.
    db = SessionLocal()
    # try/finally makes sure the session is closed no matter what happens.
    try:
        # yield hands the session to the route function and pauses here.
        yield db
    finally:
        # After the response is sent, close the session and free the connection.
        db.close()
