from decimal import Decimal
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent
PUBLIC_STORAGE_DIR = BACKEND_DIR / "storage"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=BACKEND_DIR / ".env", extra="ignore")

    database_url: str = "postgresql+asyncpg://marketplace:marketplace@localhost:5432/marketplace"
    public_url: str = "http://localhost:8000"
    mdl_per_eur: Decimal = Decimal("19.50")
    mdl_per_usd: Decimal = Decimal("17.80")

    @property
    def public_storage_url(self) -> str:
        return f"{self.public_url.rstrip('/')}/storage"


settings = Settings()
