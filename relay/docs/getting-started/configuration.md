# Configuration

Relay is configured through environment variables, a config file, or the CLI. Environment variables take precedence over config file values.

## Configuration File

Relay looks for `relay.toml` (or `relay.yaml`) in the project root or `~/.config/relay/`. Copy the example to get started:

```bash
cp relay.example.toml relay.toml
```

```toml title="relay.toml"
[server]
host = "0.0.0.0"
port = 8000
workers = 4

[database]
url = "postgresql+asyncpg://user:pass@localhost:5432/relay"
pool_size = 20
max_overflow = 10

[redis]
url = "redis://localhost:6379/0"

[agents]
default_timeout = 300
max_concurrent = 50

[logging]
level = "INFO"
format = "json"
```

## Environment Variables

### Database

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_URL` | — | PostgreSQL connection string (asyncpg required) |
| `DB_POOL_SIZE` | `20` | Connection pool size |
| `DB_MAX_OVERFLOW` | `10` | Extra connections beyond pool size |
| `DB_ECHO` | `false` | Log all SQL statements |

```bash
export DATABASE_URL="postgresql+asyncpg://user:pass@localhost:5432/relay"
```

!!! warning
    Always use the `postgresql+asyncpg://` driver. Sync drivers (`postgresql://`) are not supported.

### Redis

| Variable | Default | Description |
|----------|---------|-------------|
| `REDIS_URL` | `redis://localhost:6379/0` | Redis connection string |
| `REDIS_PASSWORD` | — | Redis authentication password |
| `REDIS_MAX_CONNECTIONS` | `50` | Connection pool size |

### API Keys

Relay supports multiple LLM providers. Set at least one:

| Variable | Provider |
|----------|----------|
| `OPENAI_API_KEY` | OpenAI |
| `ANTHROPIC_API_KEY` | Anthropic |
| `GOOGLE_API_KEY` | Google Gemini |
| `AZURE_OPENAI_API_KEY` | Azure OpenAI |
| `AZURE_OPENAI_ENDPOINT` | Azure OpenAI |
| `MISTRAL_API_KEY` | Mistral |
| `TOGETHER_API_KEY` | Together AI |
| `GROQ_API_KEY` | Groq |
| `DEEPSEEK_API_KEY` | DeepSeek |

### Server

| Variable | Default | Description |
|----------|---------|-------------|
| `RELAY_HOST` | `0.0.0.0` | Bind address |
| `RELAY_PORT` | `8000` | Listen port |
| `RELAY_WORKERS` | `1` | Uvicorn worker count |
| `RELAY_RELOAD` | `false` | Auto-reload on code changes (dev only) |
| `RELAY_SECRET_KEY` | — | JWT signing key (required in production) |

### Rate Limiting

| Variable | Default | Description |
|----------|---------|-------------|
| `RATE_LIMIT_ENABLED` | `true` | Enable rate limiting |
| `RATE_LIMIT_DEFAULT` | `100/minute` | Default per-client limit |
| `RATE_LIMIT_AGENT` | `30/minute` | Agent invocation limit |
| `RATE_LIMIT_BURST` | `10` | Burst allowance |

### SSO / OIDC

| Variable | Default | Description |
|----------|---------|-------------|
| `SSO_ENABLED` | `false` | Enable SSO authentication |
| `OIDC_CLIENT_ID` | — | OIDC client ID |
| `OIDC_CLIENT_SECRET` | — | OIDC client secret |
| `OIDC_DISCOVERY_URL` | — | OIDC well-known endpoint |
| `OIDC_REDIRECT_URI` | — | Callback URL |
| `OIDC_SCOPES` | `openid,profile,email` | Requested scopes |

### SAML

| Variable | Default | Description |
|----------|---------|-------------|
| `SAML_ENABLED` | `false` | Enable SAML authentication |
| `SAML_IDP_METADATA_URL` | — | IdP metadata XML URL |
| `SAML_SP_ENTITY_ID` | — | Service provider entity ID |
| `SAML_ACS_URL` | — | Assertion consumer service URL |

### CORS

| Variable | Default | Description |
|----------|---------|-------------|
| `CORS_ENABLED` | `true` | Enable CORS middleware |
| `CORS_ORIGINS` | `*` | Comma-separated allowed origins |
| `CORS_METHODS` | `*` | Allowed HTTP methods |
| `CORS_HEADERS` | `*` | Allowed headers |

### Logging

| Variable | Default | Description |
|----------|---------|-------------|
| `LOG_LEVEL` | `INFO` | `DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL` |
| `LOG_FORMAT` | `json` | `json` or `text` |
| `LOG_FILE` | — | Write logs to file path |

## CLI Configuration

Initialize a project config interactively:

```bash
relay init
```

View the resolved configuration:

```bash
relay config show
```

Override any config value from the command line:

```bash
relay serve --port 9000 --reload
relay serve --database-url "postgresql+asyncpg://..."
```

## Next Steps

- [First Agent](first-agent.md) — Build and run your first AI agent
