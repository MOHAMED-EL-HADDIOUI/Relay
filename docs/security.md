# Relay v2.0 Security

## Authentication

### JWT Tokens
- Access tokens: 30-minute expiry
- Refresh tokens: 7-day expiry
- HS256 signing

### API Keys
- Format: `relay_<urlsafe-32>`
- SHA-256 hashed for storage
- Configurable expiration
- Revocable

## Authorization (RBAC)

### Roles

| Role | Permissions |
|------|------------|
| ADMIN | All permissions |
| DEVELOPER | Task CRUD, tool execute, memory read/write, approval manage |
| VIEWER | Task read, memory read, approval read, metrics read |
| AGENT | Task create/read/update, tool execute, memory read/write |

### Permission Matrix

| Permission | ADMIN | DEVELOPER | VIEWER | AGENT |
|-----------|-------|-----------|--------|-------|
| task.create | ✅ | ✅ | ❌ | ✅ |
| task.read | ✅ | ✅ | ✅ | ✅ |
| task.update | ✅ | ✅ | ❌ | ✅ |
| task.cancel | ✅ | ✅ | ❌ | ❌ |
| tool.execute | ✅ | ✅ | ❌ | ✅ |
| memory.read | ✅ | ✅ | ✅ | ✅ |
| memory.write | ✅ | ✅ | ❌ | ✅ |
| approval.manage | ✅ | ✅ | ❌ | ❌ |
| user.manage | ✅ | ❌ | ❌ | ❌ |

## Tool Safety

### Risk Classification
- **LOW**: Auto-approved (search, read-only queries)
- **MEDIUM**: May require approval
- **HIGH**: Always requires approval (Python exec)
- **CRITICAL**: Always requires approval (DELETE, DROP, deployments)

### Dangerous Pattern Detection
- SQL: DROP, DELETE, TRUNCATE, ALTER
- Code: os.remove, subprocess, eval, exec
- API: delete endpoints, admin operations
