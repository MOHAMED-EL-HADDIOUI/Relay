# Troubleshooting Guide

This guide covers common issues encountered when running Relay, diagnostic tools, and how to resolve problems efficiently.

---

## Enable Debug Mode

Set the `DEBUG` environment variable to enable verbose logging:

```bash
DEBUG=relay:* npm start
```

Or for specific subsystems:

```bash
DEBUG=relay:auth,relay:db,relay:api npm start
```

Debug output is written to stderr. Redirect to a file for persistent capture:

```bash
DEBUG=relay:* npm start 2>&1 > debug.log
```

---

## Log Files

Relay writes structured JSON logs to the configured log directory (default: `./logs`).

| Log File | Content |
|---|---|
| `app.log` | Application-level events (startup, shutdown, errors) |
| `access.log` | HTTP request/response records |
| `audit.log` | Authentication and authorization events |
| `error.log` | Unhandled exceptions and stack traces |

### Log Rotation

Logs are rotated daily. Configure rotation in `config/logging.json`:

```json
{
  "rotate": {
    "maxFiles": 30,
    "maxSize": "50MB",
    "compress": true
  }
}
```

---

## Common Issues

### Application Fails to Start

**Symptom:** Process exits immediately after `npm start`.

**Possible Causes:**

1. **Missing environment variables** - Check that all required variables are defined.
   ```bash
   node -e "require('./config/env').validate()"
   ```

2. **Database unreachable** - Verify PostgreSQL is running and accessible.
   ```bash
   pg_isready -h localhost -p 5432
   ```

3. **Port already in use** - Identify the conflicting process.
   ```bash
   netstat -ano | findstr :3000
   taskkill /PID <process_id> /F
   ```

4. **Migration pending** - Run pending migrations before starting.
   ```bash
   npm run migrate:latest
   ```

### Authentication Errors

**Symptom:** Login fails with `401 Unauthorized` or `Invalid credentials`.

**Solutions:**

- Verify `auth.jwt.secret` is set and matches across all instances
- Check that the user account exists and is not locked
- Ensure clock synchronization between servers (JWT time validation)
- Confirm the Authorization header format: `Bearer <token>`

### Database Connection Pool Exhausted

**Symptom:** Requests hang or fail with `Connection pool timeout`.

**Solutions:**

```json
{
  "db": {
    "pool": {
      "min": 2,
      "max": 20,
      "idleTimeoutMillis": 30000
    }
  }
}
```

- Increase `pool.max` in your configuration
- Check for connection leaks in custom middleware
- Monitor active connections: `SELECT count(*) FROM pg_stat_activity;`

### Memory Usage Growing Over Time

**Symptom:** Process RSS memory increases steadily without releasing.

**Diagnosis:**

```bash
node --inspect server.js
```

Connect Chrome DevTools to `chrome://inspect` and take heap snapshots to identify retained objects.

**Common Causes:**

- Event listeners not cleaned up
- Large in-memory caches without eviction
- WebSocket connections not closed properly

---

## Error Codes Reference

| Code | Meaning | Resolution |
|---|---|---|
| `E_AUTH_001` | Invalid JWT signature | Regenerate the JWT secret and reissue tokens |
| `E_AUTH_002` | Token expired | Client must refresh the access token |
| `E_AUTH_003` | Insufficient permissions | User role lacks the required permission |
| `E_DB_001` | Connection refused | Verify database host, port, and firewall rules |
| `E_DB_002` | Query timeout | Optimize slow query or increase timeout setting |
| `E_DB_003` | Unique constraint violation | Resource with the same identifier already exists |
| `E_API_001` | Request body validation failed | Check request payload against schema |
| `E_API_002` | Rate limit exceeded | Reduce request frequency or contact admin |
| `E_API_003` | Resource not found | Verify the resource ID exists |
| `E_SYS_001` | Configuration missing | Set the required environment variable |
| `E_SYS_002` | Disk space insufficient | Free disk space or configure log rotation |
| `E_SYS_003` | Service dependency unavailable | Check health of Redis, PostgreSQL, or external services |

---

## Health Check

Use the health endpoint to verify system status:

```bash
curl http://localhost:3000/_health
```

Response:

```json
{
  "status": "healthy",
  "version": "4.0.0",
  "uptime": 3600,
  "dependencies": {
    "database": { "status": "up", "latency": 2 },
    "cache": { "status": "up", "latency": 1 }
  }
}
```

---

## Collecting Diagnostic Information

When reporting issues, include the following:

1. **Relay version** - `npm list relay` or check `package.json`
2. **Node.js version** - `node --version`
3. **OS and architecture** - `uname -a` (Linux/macOS) or `systeminfo` (Windows)
4. **Relevant log excerpts** - Include timestamps and error messages
5. **Configuration** - Redact secrets, but include non-sensitive settings

### Generate a Diagnostic Report

```bash
npm run diagnose
```

This produces a `diagnostic-report.json` file with system information, configuration snapshot, and recent log entries.

---

## Getting Help

1. Search existing [GitHub Issues](https://github.com/relay/relay/issues) for similar problems
2. Enable debug mode and review logs
3. Run `npm run diagnose` and attach the output
4. Open a new issue with the diagnostic information and reproduction steps
