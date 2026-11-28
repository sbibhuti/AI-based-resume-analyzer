from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = "sqlite+aiosqlite:///./careerforge.db"
    jwt_secret: str = "change-me-in-production"
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = 30
    auth_cookie_name: str = "careerforge_session"
    cookie_secure: bool = False
    openai_api_key: str | None = None
    openai_base_url: str = "https://api.openai.com/v1"
    llm_timeout_seconds: float = 90.0
    redis_url: str = "redis://localhost:6379/0"
    celery_result_expires_seconds: int = 86400
    rate_limit_enabled: bool = True
    rate_limit_window_seconds: int = 60
    rate_limit_default_per_window: int = 120
    rate_limit_auth_per_window: int = 10
    rate_limit_upload_per_window: int = 20
    rate_limit_analysis_per_window: int = 10
    rate_limit_interview_per_window: int = 20
    llm_model: str = "gpt-4o-mini"
    embedding_model: str = "text-embedding-3-small"
    embedding_dimensions: int = 1536
    max_upload_size: int = 5_000_000
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @field_validator("embedding_dimensions")
    @classmethod
    def validate_embedding_dimensions(cls, value: int) -> int:
        if value != 1536:
            raise ValueError("embedding_dimensions must remain 1536 for the current pgvector schema")
        return value


settings = Settings()