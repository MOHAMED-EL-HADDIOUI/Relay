from __future__ import annotations

import re
from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.agent.executor_v2 import AgentExecutorV2
from app.agents.capability_matcher import CapabilityMatcher
from app.agents.collaboration import CollaborationEngine
from app.agents.registry import AgentRegistry
from app.agents.specialists import create_default_agents

# v3 imports
from app.agents.supervisor import SupervisorAgent
from app.api.bench_routes import router as bench_router
from app.api.control_plane_routes import router as control_plane_router

# v4 new routers
from app.api.metrics import router as metrics_router
from app.api.routes_v2 import init_routes_v2
from app.api.routes_v2 import router as router_v2
from app.api.routes_v3 import init_v3
from app.api.routes_v3 import router as router_v3
from app.api.sso_routes import init_sso
from app.api.sso_routes import router as sso_router
from app.api.stress_routes import router as stress_router
from app.api.workflow_routes import init_workflows
from app.api.workflow_routes import router as workflow_router
from app.config import get_settings
from app.governance.budget import BudgetManager
from app.governance.policies import PolicyEngine
from app.memory.shared_memory import SharedMemory
from app.messaging.protocol import MessageBus
from app.plugins.api import router as plugin_router
from app.reliability.checkpoint import CheckpointManager
from app.reliability.circuit_breaker import CircuitBreakerRegistry
from app.reliability.idempotency import IdempotencyGuard
from app.secrets.manager import SecretsManager
from app.security.auth import AuthManager

# rate limiting
from app.security.rate_limit_middleware import RateLimitMiddleware, create_rate_limiter
from app.security.sso import SSOManager

settings = get_settings()

structlog.configure(
    processors=[
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.add_log_level,
        structlog.processors.JSONRenderer(),
    ],
    wrapper_class=structlog.BoundLogger,
    context_class=dict,
    logger_factory=structlog.PrintLoggerFactory(),
)

logger = structlog.get_logger("relay")

executor = AgentExecutorV2()

# v3 singletons
supervisor = SupervisorAgent()
registry = AgentRegistry()
message_bus = MessageBus()
policy_engine = PolicyEngine()
budget_manager = BudgetManager()
checkpoint_manager = CheckpointManager()
circuit_registry = CircuitBreakerRegistry()
idempotency = IdempotencyGuard()
secrets_manager = SecretsManager()
shared_memory = SharedMemory()
auth_manager = AuthManager()
matcher = CapabilityMatcher()
collaboration: CollaborationEngine | None = None

# rate limiter singleton
rate_limiter = create_rate_limiter()


def _init_v3_agents() -> None:
    """Register default specialist agents with the supervisor and registry."""
    agents = create_default_agents()
    for agent in agents.values():
        supervisor.register_agent(agent)
        registry.register(
            name=agent.name,
            agent_type=agent.agent_type,
            description=agent.config.description,
            capabilities=[{"name": c.name, "description": c.description} for c in agent.config.capabilities],
            allowed_tools=agent.config.allowed_tools,
        )
        message_bus.register_agent(agent.agent_id)

    policy_engine.load_default_policies()
    logger.info("v3_agents_initialized", count=len(agents))


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("relay.startup", version=settings.APP_VERSION)

    # Fail-fast startup guards so a misconfigured production deployment cannot
    # silently boot with weak defaults.
    if not settings.DEBUG and settings.SECRET_KEY == "relay-dev-secret-key-change-in-production":
        raise RuntimeError(
            "Refusing to start: SECRET_KEY is the known development default. "
            "Set RELAY_SECRET_KEY to a strong random value before starting."
        )
    if not settings.DEBUG and settings.RELAY_ADMIN_USERNAME == "admin" and settings.RELAY_ADMIN_PASSWORD == "admin":
        raise RuntimeError(
            "Refusing to start: default bootstrap admin credentials (admin/admin). "
            "Set RELAY_ADMIN_USERNAME/RELAY_ADMIN_PASSWORD before starting."
        )
    if not settings.DEBUG and "://relay:relay@" in settings.DATABASE_URL:
        raise RuntimeError(
            "Refusing to start: DATABASE_URL uses the default relay:relay credentials. "
            "Set a strong database password before starting."
        )

    # v2 init
    await executor.initialize()
    init_routes_v2(executor)

    # v3 init
    _init_v3_agents()
    message_bus.register_agent("collaboration-engine")
    global collaboration
    collaboration = CollaborationEngine(
        supervisor=supervisor,
        registry=registry,
        message_bus=message_bus,
        policy_engine=policy_engine,
        budget_manager=budget_manager,
        checkpoint_manager=checkpoint_manager,
        matcher=matcher,
    )
    init_v3(
        supervisor=supervisor,
        registry=registry,
        message_bus=message_bus,
        policy_engine=policy_engine,
        budget_manager=budget_manager,
        checkpoint_manager=checkpoint_manager,
        circuit_registry=circuit_registry,
        idempotency=idempotency,
        secrets_manager=secrets_manager,
        shared_memory=shared_memory,
        auth=auth_manager,
    )

    # v4 init
    init_workflows()
    init_sso(SSOManager())

    logger.info("relay.v4_initialized")
    yield

    logger.info("relay.shutdown")
    await executor.shutdown()


app = FastAPI(
    title=settings.APP_NAME,
    version="4.0.0",
    description="Relay v4.0 - Enterprise Multi-Agent Intelligence Platform",
    lifespan=lifespan,
    # The interactive docs/schema surface is only exposed in debug builds so a
    # production deployment does not advertise its API shape publicly.
    docs_url="/docs" if settings.DEBUG else None,
    redoc_url="/redoc" if settings.DEBUG else None,
    openapi_url="/openapi.json" if settings.DEBUG else None,
)

# --- Middleware (order matters: last added = first executed) ---

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(
    RateLimitMiddleware,
    limiter=rate_limiter,
    skip_paths=["/health", "/docs", "/openapi.json", "/metrics", "/redoc"],
)


# --- Request timing / security-header middleware ---

_X_REQUEST_ID_PATTERN = re.compile(r"^[A-Za-z0-9-]{1,64}$")


@app.middleware("http")
async def add_timing_header(request: Request, call_next):
    import time

    start = time.time()
    response = await call_next(request)
    duration = time.time() - start
    response.headers["X-Response-Time"] = f"{duration:.4f}s"

    # Never echo an attacker-controlled X-Request-ID verbatim; accept only
    # well-formed values and substitute a generated id otherwise.
    request_id = request.headers.get("X-Request-ID", "")
    if not _X_REQUEST_ID_PATTERN.match(request_id):
        import uuid

        request_id = uuid.uuid4().hex
    response.headers["X-Request-ID"] = request_id

    # Security hardening headers applied to every response.
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'none'"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
    if not settings.DEBUG:
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    return response


# --- Routers ---

# v1 (legacy)
app.include_router(router_v2, prefix="/api/v1", tags=["v1"])

# v3 (multi-agent platform)
app.include_router(router_v3, prefix="/api/v3", tags=["v3"])

# v4 new routers
app.include_router(metrics_router, tags=["metrics"])
app.include_router(workflow_router, tags=["workflows"])
app.include_router(sso_router, tags=["sso"])
app.include_router(plugin_router, tags=["plugins"])

# cloud / control plane
app.include_router(control_plane_router, tags=["control-plane"])

# bench and stress
app.include_router(bench_router, tags=["bench"])
app.include_router(stress_router, tags=["stress"])


# --- Health and root ---


@app.get("/health", tags=["health"])
async def health():
    return {
        "status": "healthy",
        "version": "4.0.0",
        "services": {
            "api": "up",
            "agents": "up",
            "workflows": "up",
            "plugins": "up",
            "control_plane": "up",
        },
    }


@app.get("/", tags=["root"])
async def root():
    return {
        "service": settings.APP_NAME,
        "version": "4.0.0",
        "description": "Enterprise Multi-Agent Intelligence Platform",
        "docs": "/docs",
        "openapi": "/openapi.json",
        "api_versions": {
            "v1": "/api/v1",
            "v3": "/api/v3",
            "cloud": "/api/cloud/v1",
        },
        "modules": {
            "agents": "/api/v3/agents",
            "workflows": "/api/v3/workflows",
            "plugins": "/api/v4/plugins",
            "bench": "/api/v3/bench",
            "stress": "/api/v3/stress",
            "sso": "/api/v3/auth/sso",
            "control_plane": "/api/cloud/v1/control-plane",
            "metrics": "/metrics",
        },
        "status": "running",
    }


@app.get("/ready", tags=["health"])
async def readiness():
    return {"status": "ready"}
