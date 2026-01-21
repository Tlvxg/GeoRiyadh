"""Application configuration using Pydantic Settings."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(env_file=".env")

    # App
    app_name: str = "SCRI API"
    debug: bool = False

    # Supabase
    supabase_url: str
    supabase_key: str

    # API Keys (for later phases)
    sentinel_hub_client_id: str = ""
    sentinel_hub_client_secret: str = ""
    google_maps_api_key: str = ""

    # Riyadh bounding box
    riyadh_lat_min: float = 24.5
    riyadh_lat_max: float = 25.0
    riyadh_lon_min: float = 46.5
    riyadh_lon_max: float = 47.0


settings = Settings()
