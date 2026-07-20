# Troubleshooting

Common issues and solutions for Relay.

## Server Issues

### Server won't start

```bash
# Check if port is already in use
lsof -i :8000

# Kill existing process
kill -9 $(lsof -t -i:8000)

# Try again
relay serve
```

### Database connection refused

```bash
# Check PostgreSQL is running
pg_isready

# Verify connection string
echo $DATABASE_URL

# Test connection
psql $DATABASE_URL -c "SELECT 1"
```

### Redis connection refused

```bash
# Check Redis is running
redis-cli ping

# Should return PONG
```

## API Issues

### 401 Unauthorized

```bash
# Re-login
relay login --token YOUR_TOKEN

# Or set token in config
relay config set token YOUR_TOKEN
```

### 429 Rate Limited

```bash
# Wait for rate limit window to reset
# Or increase rate limit in config
export RATE_LIMIT_RPM=200
```

### 500 Internal Server Error

```bash
# Check server logs
relay doctor

# Enable debug logging
export LOG_LEVEL=debug
relay serve
```

## CLI Issues

### Command not found

```bash
# Ensure Relay is installed
pip install relay-ai

# Or reinstall
pip install -e ".[dev]"
```

### Permission denied

```bash
# Fix permissions
chmod +x $(which relay)
```

## Agent Issues

### Agent not responding

```bash
# Check agent status
relay agents status

# Check fleet
relay agents list
```

### LLM provider errors

```bash
# Verify API key
echo $ANTHROPIC_API_KEY

# Test connection
relay doctor
```

## Workflow Issues

### Workflow execution failed

```bash
# Check workflow definition
relay workflows validate my_workflow

# View workflow details
relay workflows get my_workflow
```

### Step timeout

```bash
# Increase timeout in workflow YAML
steps:
  - id: slow_step
    timeout_seconds: 600
```

## Monitoring Issues

### Metrics not available

```bash
# Check Prometheus is running
curl http://localhost:9090/-/healthy

# Check Relay metrics endpoint
curl http://localhost:8000/metrics
```

### Grafana dashboards not loading

```bash
# Check Grafana is running
curl http://localhost:3001/api/health

# Verify datasource configuration
curl http://localhost:3001/api/datasources
```

## Getting Help

- [Documentation](https://relay.dev/docs)
- [GitHub Issues](https://github.com/relay/relay/issues)
- [Discord Community](https://discord.gg/relay)
