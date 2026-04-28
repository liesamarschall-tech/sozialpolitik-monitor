from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    APP_NAME: str = "Sozialpolitik Monitor"
    TZ: str = "Europe/Berlin"
    DATABASE_URL: str = "sqlite:///./monitor.db"
    SOURCES_FILE: str = "./sources.yaml"
    TOPICS_FILE: str = "./topics.yaml"
    USER_AGENT: str = "SozialpolitikMonitor/0.1"
    DEFAULT_POLLING_MINUTES: int = 60

    # LLM
    LLM_PROVIDER: str = "none"   # none | openai_compat | ollama
    LLM_BASE_URL: str = "https://api.openai.com/v1"
    LLM_API_KEY: str = ""
    LLM_MODEL: str = "gpt-4o-mini"
    LLM_TEMPERATURE: float = 0.2

    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "llama3.1:8b"

    # Alerts
    ALERTS_POLLING_MINUTES: int = 30

    # SMTP
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USERNAME: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM: str = "monitor@example.org"

settings = Settings()
