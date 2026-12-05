"""
Centralised application settings.

Everything the app needs from the environment is read *once*, here, and validated
by Pydantic. No other module reads os.environ directly - that keeps configuration
auditable for a reviewer and makes the SQLite -> Postgres switch a one-line change.
"""

from functools import lru_cache

from pydantic import AliasChoices, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="NUTRIVA_",
        extra="ignore",
        case_sensitive=False,
    )

    # --- Identity ---
    app_name: str = "NUTRIVA API"
    environment: str = "development"

    # --- Security ---
    secret_key: str = "dev-only-change-me-in-production"  # see DEFAULT_SECRET
    access_token_expire_minutes: int = 60 * 24 * 7  # 7 days
    jwt_algorithm: str = "HS256"

    # --- Database ---
    # Default is SQLite in the backend folder. Set NUTRIVA_DATABASE_URL to a
    # postgresql+psycopg://... URL for deployment; the ORM layer is unchanged.
    database_url: str = "sqlite:///./nutriva.db"

    # --- CORS ---
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    # Any Vercel deployment of the frontend may call the API directly too.
    cors_origin_regex: str = r"https://[a-z0-9-]+\.vercel\.app"

    # --- AI (Gemini) - optional; deterministic fallbacks run when unset ---
    # These two are documented (README, .env.example, render.yaml) WITHOUT the
    # NUTRIVA_ prefix, so accept both spellings. Without the alias the prefix
    # rule silently ignored GEMINI_API_KEY and AI never switched on.
    gemini_api_key: str = Field(
        default="", validation_alias=AliasChoices("GEMINI_API_KEY", "NUTRIVA_GEMINI_API_KEY")
    )
    gemini_model: str = Field(
        default="gemini-2.5-flash",
        validation_alias=AliasChoices("GEMINI_MODEL", "NUTRIVA_GEMINI_MODEL"),
    )

    @field_validator("database_url")
    @classmethod
    def _normalise_db_url(cls, v: str) -> str:
        # Hosts (Render, Neon, Supabase) hand out postgres:// or postgresql://
        # URLs. SQLAlchemy needs the driver named explicitly to use psycopg 3.
        v = v.strip()
        for prefix in ("postgres://", "postgresql://"):
            if v.startswith(prefix):
                return "postgresql+psycopg://" + v[len(prefix):]
        return v

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def ai_enabled(self) -> bool:
        return bool(self.gemini_api_key.strip())


DEFAULT_SECRET = "dev-only-change-me-in-production"


@lru_cache
def get_settings() -> Settings:
    """Cached accessor so settings are parsed exactly once per process."""
    s = Settings()
    if s.environment == "production" and s.secret_key == DEFAULT_SECRET:
        # Refuse to boot a public deployment whose JWTs anyone could forge.
        raise RuntimeError(
            "NUTRIVA_SECRET_KEY must be set to a strong value in production."
        )
    return s
