from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration. Every field can be overridden with OFFERPILOT_* env vars."""

    model_config = SettingsConfigDict(env_file=".env", env_prefix="OFFERPILOT_", extra="ignore")

    app_name: str = "OfferPilot"
    version: str = "1.0.0"
    database_url: str = "sqlite+aiosqlite:///./offerpilot.db"

    # Any OpenAI-compatible endpoint unlocks LLM-backed writing inside each agent.
    # Without a key the agents fall back to the built-in deterministic reasoning engine.
    llm_api_key: str | None = None
    llm_base_url: str = "https://api.openai.com/v1"
    llm_model: str = "gpt-4o-mini"
    llm_timeout_seconds: float = 45.0

    cors_origins: str = "*"

    @property
    def llm_enabled(self) -> bool:
        return bool(self.llm_api_key)

    @property
    def cors_origin_list(self) -> list[str]:
        if self.cors_origins.strip() == "*":
            return ["*"]
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()