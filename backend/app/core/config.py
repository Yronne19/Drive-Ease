# pydantic-settings lets us describe settings as a normal Python class.
from pydantic_settings import BaseSettings, SettingsConfigDict


# This class holds every setting of the app in one place.
class Settings(BaseSettings):
    # Tell pydantic to also read values from the ".env" file in the project root.
    # extra="ignore" means keys in .env that we do not list here are simply skipped.
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # The name shown in the automatic documentation page at /docs.
    APP_NAME: str = "Drive Ease Car Rental Management"

    # Laragon's default MySQL connection (root with no password).
    DATABASE_URL: str = "mysql+pymysql://root:@127.0.0.1:3306/drive_ease"

    # Set a long random value in .env before deploying.
    SECRET_KEY: str = "change-this-secret-key-in-env"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24
    CORS_ORIGINS: str = "http://127.0.0.1:8550,http://localhost:8550"


# We create ONE settings object here and import it everywhere else,
# so the .env file is only read once.
settings = Settings()
