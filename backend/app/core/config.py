# pydantic-settings lets us describe settings as a normal Python class.
from pydantic_settings import BaseSettings, SettingsConfigDict


# This class holds every setting of the app in one place.
class Settings(BaseSettings):
    # Tell pydantic to also read values from the ".env" file in the project root.
    # extra="ignore" means keys in .env that we do not list here are simply skipped.
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # The name shown in the automatic documentation page at /docs.
    APP_NAME: str = "Drive Ease Car Rental Management"

    # Where the data is stored. "sqlite:///./drive_ease.db" = one local file.
    # A value put in .env overrides this default automatically.
    DATABASE_URL: str = "sqlite:///./drive_ease.db"


# We create ONE settings object here and import it everywhere else,
# so the .env file is only read once.
settings = Settings()
