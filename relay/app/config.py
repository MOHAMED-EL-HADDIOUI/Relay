from pydantic_settings import BaseSettings
from functools import lru_cache

class Settings(BaseSettings):
    APP_NAME: str = "Relay"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"
    REDIS_TTL_SECONDS: int = 3600

    # PostgreSQL
    DATABASE_URL: str = "postgresql+asyncpg://relay:relay@localhost:5432/relay"
    DATABASE_POOL_SIZE: int = 10

    # LLM Provider
    LLM_PROVIDER: str = "claude"
    CLAUDE_API_KEY: str = ""
    CLAUDE_MODEL: str = "claude-sonnet-4-20250514"
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o"
    GEMINI_API_KEY: str = ""
    DEEPSEEK_API_KEY: str = ""
    LOCAL_LLM_URL: str = ""

    # Security
    SECRET_KEY: str = "relay-dev-secret-key-change-in-production"

    # Safety
    APPROVAL_TIMEOUT_SECONDS: int = 300
    AUTO_approve_LOW_RISK: bool = True

    # Tracing
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "json"

    # Prometheus
    METRICS_ENABLED: bool = True

    # Rate Limiting
    RATE_LIMIT_ENABLED: bool = True
    RATE_LIMIT_RPM: int = 120
    RATE_LIMIT_RPH: int = 5000
    RATE_LIMIT_RPD: int = 50000
    RATE_LIMIT_BURST: int = 20

    # SSO
    SSO_ENABLED: bool = False
    OIDC_CLIENT_ID: str = ""
    OIDC_CLIENT_SECRET: str = ""
    OIDC_ISSUER: str = ""
    SAML_ENTITY_ID: str = ""
    SAML_SSO_URL: str = ""

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}

@lru_cache()
def get_settings() -> Settings:
    return Settings()
