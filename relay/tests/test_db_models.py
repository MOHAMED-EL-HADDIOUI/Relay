"""Import-level and schema sanity checks for the SQLAlchemy persistence layer.

``app.db.models`` and ``app.db.connection`` are pure module-level
definitions; importing them executes the full Python-side schema contract
(column typing, indexes, relationships, enums) without needing a database.
These tests pin that contract so schema drift is caught at test time rather
than first migration.
"""

from app.db import connection as db_connection
from app.db import models
from app.db.models import (
    APIKey,
    Approval,
    Base,
    LLMUsage,
    Memory,
    MemoryCategory,
    RiskLevel,
    Task,
    TaskStatus,
    TaskStep,
    TraceEvent,
    User,
    UserRole,
)


def test_all_models_registered():
    tables = set(Base.metadata.tables)
    expected = {
        "tasks",
        "task_steps",
        "trace_events",
        "memories",
        "approvals",
        "users",
        "api_keys",
        "llm_usage",
    }
    assert expected.issubset(tables)


def test_task_columns():
    cols = {c.name: c for c in Task.__table__.columns}
    for name in ["id", "task", "status", "plan", "result", "created_by", "created_at", "completed_at"]:
        assert name in cols
    assert not cols["task"].nullable
    assert not cols["status"].nullable


def test_task_enum_defaults():
    task = Task.__table__
    assert task.c.status.default.arg == TaskStatus.IDLE
    assert task.c.priority.default.arg == 0
    assert task.c.timeout_seconds.default.arg == 300
    assert task.c.max_retries.default.arg == 3


def test_task_status_values():
    assert TaskStatus.IDLE.value == "IDLE"
    assert TaskStatus.COMPLETED.value == "COMPLETED"
    assert TaskStatus.WAITING_HUMAN_APPROVAL.value == "WAITING_HUMAN_APPROVAL"


def test_risk_level_values():
    assert RiskLevel.CRITICAL.value == "CRITICAL"
    assert RiskLevel.HIGH.value == "HIGH"


def test_user_role_values():
    assert UserRole.ADMIN.value == "ADMIN"
    assert UserRole.AGENT.value == "AGENT"


def test_memory_category_values():
    assert MemoryCategory.EPISODIC.value == "episodic"
    assert MemoryCategory.SEMANTIC.value == "semantic"
    assert MemoryCategory.PROCEDURAL.value == "procedural"


def test_task_step_columns_and_fk():
    step = TaskStep.__table__
    assert step.c["task_id"].foreign_keys
    assert step.c["step_index"].nullable is False
    assert step.c["tool"].nullable is False


def test_trace_event_columns():
    cols = {c.name: c for c in TraceEvent.__table__.columns}
    assert "span_id" in cols
    assert "parent_span_id" in cols
    assert "metadata" in cols


def test_memory_columns():
    cols = {c.name: c for c in Memory.__table__.columns}
    assert cols["importance_score"].default.arg == 0.5
    assert cols["access_count"].default.arg == 0
    assert "compressed_from" in cols
    assert cols["is_compressed"].default.arg is False


def test_user_unique_constraints():
    cols = {c.name: c for c in User.__table__.columns}
    assert cols["username"].unique is True
    assert cols["email"].unique is True
    assert cols["hashed_password"].nullable is False


def test_api_key_columns():
    cols = {c.name: c for c in APIKey.__table__.columns}
    assert cols["key_hash"].unique is True
    assert cols["name"].nullable is False
    assert cols["is_active"].default.arg is True


def test_llm_usage_defaults():
    usage = LLMUsage.__table__
    assert usage.c["total_tokens"].default.arg == 0
    assert usage.c["cost_usd"].default.arg == 0.0
    assert usage.c["provider"].nullable is False


def test_approval_columns():
    cols = {c.name: c for c in Approval.__table__.columns}
    assert cols["expires_at"].nullable is False
    assert cols["action"].nullable is False
    assert "decided_by" in cols


def test_indexes_present():
    task_indexes = {ix.name for ix in Task.__table__.indexes}
    assert "idx_tasks_status" in task_indexes
    assert "idx_tasks_created_at" in task_indexes
    trace_indexes = {ix.name for ix in TraceEvent.__table__.indexes}
    assert "idx_trace_events_task_id" in trace_indexes
    user_indexes = {ix.name for ix in User.__table__.indexes}
    assert "idx_users_username" in user_indexes


def test_relationships_wired():
    assert "steps" in Task.__mapper__.relationships
    assert "traces" in Task.__mapper__.relationships
    assert "approvals" in Task.__mapper__.relationships
    assert "api_keys" in User.__mapper__.relationships


def test_cascade_delete():
    from sqlalchemy.orm.properties import RelationshipProperty

    rel: RelationshipProperty = Task.__mapper__.relationships["steps"]
    assert "delete-orphan" in set(rel.cascade)


def test_connection_module_constructs_engine():
    assert db_connection.engine is not None
    assert db_connection.async_session_factory is not None
    assert db_connection.get_db is not None


def test_enums_str_subclass():
    assert str(TaskStatus.FAILED) == "FAILED"
    assert str(RiskLevel.LOW) == "LOW"
    assert isinstance(models.TaskStatus.EXECUTING, str)
