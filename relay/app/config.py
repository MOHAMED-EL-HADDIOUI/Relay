from functools import lru_cache

from pydantic_settings import BaseSettings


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
    # WARNING: the default is DEV ONLY. Set a strong value in production
    # (env RELAY_SECRET_KEY). The server refuses to boot with the default in
    # non-DEBUG mode rather than silently signing tokens with a known key.
    SECRET_KEY: str = "relay-dev-secret-key-change-in-production"

    # Bootstrap admin credentials (used by POST /api/v1/auth/login demo path).
    # In production set RELAY_ADMIN_USERNAME/RELAY_ADMIN_PASSWORD via env.
    RELAY_ADMIN_USERNAME: str = "admin"
    RELAY_ADMIN_PASSWORD: str = "admin"

    # CORS. Never combine a wildcard origin list with allow_credentials=True.
    CORS_ORIGINS: list[str] = [
        "http://localhost:3000",
        "http://localhost:4173",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:4173",
    ]

    # Trusted proxy CIDRs (e.g. your load balancer / ingress). X-Forwarded-For
    # is only honored when the direct peer is one of these; otherwise the
    # socket peer address is used for rate limiting.
    TRUSTED_PROXIES: list[str] = []

    # API_CLIENT_TOOL SSRF guard: private/loopback/link-local/multicast hosts
    # are blocked unless allowlisted here or ALLOW_PRIVATE_API_ENDPOINTS=true.
    ALLOWED_API_HOSTS: list[str] = []
    ALLOW_PRIVATE_API_ENDPOINTS: bool = False

    # Python code execution: "docker" sandboxes in Docker; "auto" also requires
    # the Docker sandbox but tolerates either mode being unavailable; "local"
    # runs unsandboxed (dev only). Execution never silently falls back from a
    # sandbox to the host — unsandboxed execution only happens under explicit
    # "local". Defaults to "auto" so the suite passes without Docker; set
    # "docker" in prod.
    CODE_EXECUTION_SANDBOX_MODE: str = "auto"

    # Fail-closed switch for unsandboxed execution: the explicit "local" sandbox
    # mode is refused unless this is enabled (e.g. for local development/tests).
    ALLOW_UNSANDBOXED_EXECUTION: bool = False

    # API-key store: when set to a file path, API keys are persisted there
    # (encrypted with a key derived from SECRET_KEY). Empty means in-memory only.
    API_KEY_STORE_PATH: str = ""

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


@lru_cache
def get_settings() -> Settings:
    return Settings()
