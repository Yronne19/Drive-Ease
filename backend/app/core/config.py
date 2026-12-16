# pydantic-settings lets us describe settings as a normal Python class.
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# backend/ folder, so the .env file is found from any working folder.
BACKEND_DIR = Path(__file__).resolve().parents[2]
# Laragon MySQL: default user is root. Put your MariaDB/MySQL password in .env.
DEFAULT_DATABASE_URL = (
    "mysql+pymysql://root:12345@127.0.0.1:3306/drive_ease?charset=utf8mb4"
)

# DriveEase serves one pickup point only: Tagum City, Davao del Norte.
SERVICE_CITY = "Tagum City, Davao del Norte"


class Settings(BaseSettings):
    # Tell pydantic to also read values from the ".env" file in the backend root.
    # extra="ignore" means keys in .env that we do not list here are simply skipped.
    model_config = SettingsConfigDict(
        env_file=str(BACKEND_DIR / ".env"),
        extra="ignore",
    )

    # The name shown in the automatic documentation page at /docs.
    APP_NAME: str = "Drive Ease Car Rental Management"

    # Local Laragon MySQL/MariaDB database. The sync pymysql URL is converted
    # to an async driver URL in app/database/connection.py.
    DATABASE_URL: str = DEFAULT_DATABASE_URL

    # Set a long random value in .env before deploying.
    SECRET_KEY: str = "OfqrtccopX6B2k3NogVgpPYFcwkT73R18f2myXUXBT4y2EDpjGwple7H-yKLxiVqR9Yx_OyJwv477ciM7Nc0OQ"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24
    CORS_ORIGINS: str = "http://127.0.0.1:8550,http://localhost:8550"

    # Where backend logs go (relative paths are resolved from backend/).
    LOG_LEVEL: str = "INFO"
    LOG_DIR: str = "logs"


# We create ONE settings object here and import it everywhere else,
# so the .env file is only read once.
settings = Settings()
