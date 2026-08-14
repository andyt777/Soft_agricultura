"""Configurare centralizata a aplicatiei.

Toate valorile vin din variabile de mediu (sau din fisierul .env in local).
Nu se hardcodeaza niciun secret in cod.
"""

from functools import lru_cache
from typing import Annotated, Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=True,
    )

    # --- General ---
    ENV: Literal["local", "staging", "production"] = "local"
    DEBUG: bool = True
    PROJECT_NAME: str = "TerraMoist API"
    VERSION: str = "0.1.0"
    API_V1_PREFIX: str = "/api/v1"

    # --- Baza de date ---
    # DSN asincron (asyncpg). Alembic isi construieste singur varianta sincrona.
    DATABASE_URL: str = "postgresql+asyncpg://terramoist:terramoist@db:5432/terramoist"
    DB_ECHO: bool = False
    DB_POOL_SIZE: int = 5
    DB_MAX_OVERFLOW: int = 10

    # --- Securitate (folosite din Etapa 3 incolo) ---
    SECRET_KEY: str = Field(default="change-me-in-env", min_length=8)
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 14
    JWT_ALGORITHM: str = "HS256"

    # --- CORS ---
    # NoDecode: fara el, sursa de env incearca json.loads() pe valoare inainte de
    # validatorul de mai jos, iar formatul "http://a,http://b" ar crapa.
    CORS_ORIGINS: Annotated[list[str], NoDecode] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]

    # --- Furnizori de date externe ---
    SATELLITE_PROVIDER: Literal["mock", "cdse"] = "mock"
    CDSE_CLIENT_ID: str | None = None
    CDSE_CLIENT_SECRET: str | None = None
    CDSE_TOKEN_URL: str = (
        "https://identity.dataspace.copernicus.eu/auth/realms/CDSE/protocol/openid-connect/token"
    )
    CDSE_BASE_URL: str = "https://sh.dataspace.copernicus.eu"

    WEATHER_PROVIDER: Literal["mock", "open-meteo"] = "open-meteo"
    OPEN_METEO_BASE_URL: str = "https://api.open-meteo.com/v1"

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def _split_origins(cls, v: object) -> object:
        """Permite CORS_ORIGINS="http://a,http://b" in .env."""
        if isinstance(v, str) and not v.strip().startswith("["):
            return [item.strip() for item in v.split(",") if item.strip()]
        return v

    @property
    def sync_database_url(self) -> str:
        """DSN sincron, folosit de Alembic si de scripturi utilitare."""
        return self.DATABASE_URL.replace("+asyncpg", "+psycopg2").replace(
            "postgresql+psycopg2", "postgresql"
        )

    @property
    def satellite_configured(self) -> bool:
        return bool(self.CDSE_CLIENT_ID and self.CDSE_CLIENT_SECRET)


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
