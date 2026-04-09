"""Central config — all secrets from environment variables."""
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # WhatsApp Cloud API
    WA_ACCESS_TOKEN: str = ""
    WA_PHONE_NUMBER_ID: str = ""
    WA_VERIFY_TOKEN: str = "jewel_verify_2025"
    WA_API_VERSION: str = "v19.0"

    # AI APIs
    REPLICATE_API_TOKEN: str = ""
    STABILITY_API_KEY: str = ""

    # Storage
    SUPABASE_URL: str = ""
    SUPABASE_KEY: str = ""
    CLOUDFLARE_R2_BUCKET: str = ""
    CLOUDFLARE_R2_ENDPOINT: str = ""
    CLOUDFLARE_R2_ACCESS_KEY: str = ""
    CLOUDFLARE_R2_SECRET_KEY: str = ""

    # Redis
    REDIS_URL: str = "redis://localhost:6379"

    # App
    BASE_URL: str = "https://your-domain.com"
    ENV: str = "development"

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
