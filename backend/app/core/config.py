from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings for UDAY AI backend."""

    app_name: str = "UDAY AI Backend"
    app_version: str = "0.10.0-phase10"
    environment: str = "development"
    frontend_origins: str = "http://127.0.0.1:5173,http://localhost:5173,http://127.0.0.1:5174,http://localhost:5174,http://127.0.0.1:8000,http://localhost:8000"
    # Security/input hardening limits (defense in depth)
    max_user_text_chars: int = 1000
    max_ws_message_chars: int = 8000

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.frontend_origins.split(",") if origin.strip()]


settings = Settings()
