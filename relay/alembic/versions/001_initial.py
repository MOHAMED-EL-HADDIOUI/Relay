"""Initial database schema

Revision ID: 001_initial
Revises:
Create Date: 2025-01-15
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID

from alembic import op

revision: str = "001_initial"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Enums
    taskstatus = sa.Enum(
        "IDLE",
        "PLANNING",
        "EXECUTING",
        "WAITING_HUMAN_APPROVAL",
        "MEMORY_UPDATE",
        "COMPLETED",
        "FAILED",
        "CANCELLED",
        name="taskstatus",
    )
    taskstatus.create(op.get_bind(), checkfirst=True)

    risklevel = sa.Enum("LOW", "MEDIUM", "HIGH", "CRITICAL", name="risklevel")
    risklevel.create(op.get_bind(), checkfirst=True)

    userrole = sa.Enum("ADMIN", "DEVELOPER", "VIEWER", "AGENT", name="userrole")
    userrole.create(op.get_bind(), checkfirst=True)

    memorycategory = sa.Enum("episodic", "semantic", "procedural", name="memorycategory")
    memorycategory.create(op.get_bind(), checkfirst=True)

    # Users table
    op.create_table(
        "users",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("username", sa.String(100), unique=True, nullable=False),
        sa.Column("email", sa.String(255), unique=True, nullable=False),
        sa.Column("hashed_password", sa.String(255), nullable=False),
        sa.Column("role", userrole, default="VIEWER", nullable=False),
        sa.Column("is_active", sa.Boolean, default=True),
        sa.Column("created_at", sa.DateTime, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime, server_default=sa.func.now()),
    )
    op.create_index("idx_users_username", "users", ["username"])
    op.create_index("idx_users_email", "users", ["email"])

    # API Keys table
    op.create_table(
        "api_keys",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("key_hash", sa.String(255), unique=True, nullable=False),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("permissions", ARRAY(sa.String), default=[]),
        sa.Column("is_active", sa.Boolean, default=True),
        sa.Column("last_used_at", sa.DateTime, nullable=True),
        sa.Column("expires_at", sa.DateTime, nullable=True),
        sa.Column("created_at", sa.DateTime, server_default=sa.func.now()),
    )
    op.create_index("idx_api_keys_user_id", "api_keys", ["user_id"])
    op.create_index("idx_api_keys_key_hash", "api_keys", ["key_hash"])

    # Tasks table
    op.create_table(
        "tasks",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("task", sa.Text, nullable=False),
        sa.Column("status", taskstatus, default="IDLE", nullable=False),
        sa.Column("plan", JSONB, nullable=True),
        sa.Column("current_step", sa.Integer, default=0),
        sa.Column("completed_steps", ARRAY(sa.Integer), default=[]),
        sa.Column("result", sa.Text, nullable=True),
        sa.Column("error", sa.Text, nullable=True),
        sa.Column("priority", sa.Integer, default=0),
        sa.Column("timeout_seconds", sa.Integer, default=300),
        sa.Column("max_retries", sa.Integer, default=3),
        sa.Column("retry_count", sa.Integer, default=0),
        sa.Column("created_by", UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("created_at", sa.DateTime, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime, server_default=sa.func.now()),
        sa.Column("started_at", sa.DateTime, nullable=True),
        sa.Column("completed_at", sa.DateTime, nullable=True),
    )
    op.create_index("idx_tasks_status", "tasks", ["status"])
    op.create_index("idx_tasks_created_at", "tasks", ["created_at"])
    op.create_index("idx_tasks_created_by", "tasks", ["created_by"])

    # Task Steps table
    op.create_table(
        "task_steps",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("task_id", UUID(as_uuid=True), sa.ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False),
        sa.Column("step_index", sa.Integer, nullable=False),
        sa.Column("action", sa.Text, nullable=False),
        sa.Column("tool", sa.String(50), nullable=False),
        sa.Column("parameters", JSONB, default={}),
        sa.Column("depends_on", ARRAY(sa.Integer), default=[]),
        sa.Column("risk_level", risklevel, default="LOW"),
        sa.Column("status", sa.String(20), default="pending"),
        sa.Column("result", JSONB, nullable=True),
        sa.Column("error", sa.Text, nullable=True),
        sa.Column("duration_ms", sa.Float, nullable=True),
        sa.Column("created_at", sa.DateTime, server_default=sa.func.now()),
    )
    op.create_index("idx_task_steps_task_id", "task_steps", ["task_id"])
    op.create_index("idx_task_steps_status", "task_steps", ["status"])

    # Trace Events table
    op.create_table(
        "trace_events",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("task_id", UUID(as_uuid=True), sa.ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False),
        sa.Column("event_type", sa.String(50), nullable=False),
        sa.Column("step_index", sa.Integer, nullable=True),
        sa.Column("tool", sa.String(50), nullable=True),
        sa.Column("input_data", JSONB, nullable=True),
        sa.Column("output_data", JSONB, nullable=True),
        sa.Column("duration_ms", sa.Float, nullable=True),
        sa.Column("success", sa.Boolean, default=True),
        sa.Column("error", sa.Text, nullable=True),
        sa.Column("metadata", JSONB, default={}),
        sa.Column("span_id", sa.String(64), nullable=True),
        sa.Column("parent_span_id", sa.String(64), nullable=True),
        sa.Column("created_at", sa.DateTime, server_default=sa.func.now()),
    )
    op.create_index("idx_trace_events_task_id", "trace_events", ["task_id"])
    op.create_index("idx_trace_events_event_type", "trace_events", ["event_type"])
    op.create_index("idx_trace_events_created_at", "trace_events", ["created_at"])

    # Memories table
    op.create_table(
        "memories",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("category", memorycategory, nullable=False),
        sa.Column("content", sa.Text, nullable=False),
        sa.Column("embedding", sa.String, nullable=True),
        sa.Column("metadata", JSONB, default={}),
        sa.Column("importance_score", sa.Float, default=0.5),
        sa.Column("access_count", sa.Integer, default=0),
        sa.Column("last_accessed_at", sa.DateTime, nullable=True),
        sa.Column("expires_at", sa.DateTime, nullable=True),
        sa.Column("is_compressed", sa.Boolean, default=False),
        sa.Column("compressed_from", ARRAY(UUID(as_uuid=True)), default=[]),
        sa.Column("source_task_id", UUID(as_uuid=True), sa.ForeignKey("tasks.id"), nullable=True),
        sa.Column("created_by", UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("created_at", sa.DateTime, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime, server_default=sa.func.now()),
    )
    op.create_index("idx_memories_category", "memories", ["category"])
    op.create_index("idx_memories_importance", "memories", ["importance_score"])
    op.create_index("idx_memories_created_at", "memories", ["created_at"])
    op.create_index("idx_memories_expires_at", "memories", ["expires_at"])

    # Approvals table
    op.create_table(
        "approvals",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("task_id", UUID(as_uuid=True), sa.ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False),
        sa.Column("step_index", sa.Integer, nullable=True),
        sa.Column("action", sa.Text, nullable=False),
        sa.Column("tool", sa.String(50), nullable=False),
        sa.Column("risk_level", risklevel, nullable=False),
        sa.Column("details", JSONB, default={}),
        sa.Column("decision", sa.String(20), nullable=True),
        sa.Column("decision_reason", sa.Text, nullable=True),
        sa.Column("decided_by", UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("expires_at", sa.DateTime, nullable=False),
        sa.Column("decided_at", sa.DateTime, nullable=True),
        sa.Column("created_at", sa.DateTime, server_default=sa.func.now()),
    )
    op.create_index("idx_approvals_task_id", "approvals", ["task_id"])
    op.create_index("idx_approvals_decision", "approvals", ["decision"])
    op.create_index("idx_approvals_expires_at", "approvals", ["expires_at"])

    # LLM Usage table
    op.create_table(
        "llm_usage",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("task_id", UUID(as_uuid=True), sa.ForeignKey("tasks.id"), nullable=True),
        sa.Column("provider", sa.String(50), nullable=False),
        sa.Column("model", sa.String(100), nullable=False),
        sa.Column("input_tokens", sa.Integer, default=0),
        sa.Column("output_tokens", sa.Integer, default=0),
        sa.Column("total_tokens", sa.Integer, default=0),
        sa.Column("cost_usd", sa.Float, default=0.0),
        sa.Column("duration_ms", sa.Float, default=0.0),
        sa.Column("created_at", sa.DateTime, server_default=sa.func.now()),
    )
    op.create_index("idx_llm_usage_task_id", "llm_usage", ["task_id"])
    op.create_index("idx_llm_usage_provider", "llm_usage", ["provider"])
    op.create_index("idx_llm_usage_created_at", "llm_usage", ["created_at"])


def downgrade() -> None:
    op.drop_table("llm_usage")
    op.drop_table("approvals")
    op.drop_table("memories")
    op.drop_table("trace_events")
    op.drop_table("task_steps")
    op.drop_table("tasks")
    op.drop_table("api_keys")
    op.drop_table("users")

    sa.Enum(name="memorycategory").drop(op.get_bind(), checkfirst=True)
    sa.Enum(name="userrole").drop(op.get_bind(), checkfirst=True)
    sa.Enum(name="risklevel").drop(op.get_bind(), checkfirst=True)
    sa.Enum(name="taskstatus").drop(op.get_bind(), checkfirst=True)
