from __future__ import annotations

import enum
import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy import (
    Enum as SAEnum,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID
from sqlalchemy.orm import DeclarativeBase, relationship


class Base(DeclarativeBase):
    pass


class TaskStatus(enum.StrEnum):
    IDLE = "IDLE"
    PLANNING = "PLANNING"
    EXECUTING = "EXECUTING"
    WAITING_HUMAN_APPROVAL = "WAITING_HUMAN_APPROVAL"
    MEMORY_UPDATE = "MEMORY_UPDATE"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class RiskLevel(enum.StrEnum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class UserRole(enum.StrEnum):
    ADMIN = "ADMIN"
    DEVELOPER = "DEVELOPER"
    VIEWER = "VIEWER"
    AGENT = "AGENT"


class MemoryCategory(enum.StrEnum):
    EPISODIC = "episodic"
    SEMANTIC = "semantic"
    PROCEDURAL = "procedural"


class Task(Base):
    __tablename__ = "tasks"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    task = Column(Text, nullable=False)
    status = Column(SAEnum(TaskStatus), default=TaskStatus.IDLE, nullable=False)
    plan = Column(JSONB, nullable=True)
    current_step = Column(Integer, default=0)
    completed_steps = Column(ARRAY(Integer), default=[])
    result = Column(Text, nullable=True)
    error = Column(Text, nullable=True)
    priority = Column(Integer, default=0)
    timeout_seconds = Column(Integer, default=300)
    max_retries = Column(Integer, default=3)
    retry_count = Column(Integer, default=0)
    created_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)

    steps = relationship("TaskStep", back_populates="task", cascade="all, delete-orphan")
    traces = relationship("TraceEvent", back_populates="task", cascade="all, delete-orphan")
    approvals = relationship("Approval", back_populates="task", cascade="all, delete-orphan")

    __table_args__ = (
        Index("idx_tasks_status", "status"),
        Index("idx_tasks_created_at", "created_at"),
        Index("idx_tasks_created_by", "created_by"),
    )


class TaskStep(Base):
    __tablename__ = "task_steps"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    task_id = Column(UUID(as_uuid=True), ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False)
    step_index = Column(Integer, nullable=False)
    action = Column(Text, nullable=False)
    tool = Column(String(50), nullable=False)
    parameters = Column(JSONB, default={})
    depends_on = Column(ARRAY(Integer), default=[])
    risk_level = Column(SAEnum(RiskLevel), default=RiskLevel.LOW)
    status = Column(String(20), default="pending")
    result = Column(JSONB, nullable=True)
    error = Column(Text, nullable=True)
    duration_ms = Column(Float, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    task = relationship("Task", back_populates="steps")

    __table_args__ = (
        Index("idx_task_steps_task_id", "task_id"),
        Index("idx_task_steps_status", "status"),
    )


class TraceEvent(Base):
    __tablename__ = "trace_events"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    task_id = Column(UUID(as_uuid=True), ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False)
    event_type = Column(String(50), nullable=False)
    step_index = Column(Integer, nullable=True)
    tool = Column(String(50), nullable=True)
    input_data = Column(JSONB, nullable=True)
    output_data = Column(JSONB, nullable=True)
    duration_ms = Column(Float, nullable=True)
    success = Column(Boolean, default=True)
    error = Column(Text, nullable=True)
    metadata_ = Column("metadata", JSONB, default={})
    span_id = Column(String(64), nullable=True)
    parent_span_id = Column(String(64), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    task = relationship("Task", back_populates="traces")

    __table_args__ = (
        Index("idx_trace_events_task_id", "task_id"),
        Index("idx_trace_events_event_type", "event_type"),
        Index("idx_trace_events_created_at", "created_at"),
    )


class Memory(Base):
    __tablename__ = "memories"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    category = Column(SAEnum(MemoryCategory), nullable=False)
    content = Column(Text, nullable=False)
    embedding = Column(String, nullable=True)
    metadata_ = Column("metadata", JSONB, default={})
    importance_score = Column(Float, default=0.5)
    access_count = Column(Integer, default=0)
    last_accessed_at = Column(DateTime, nullable=True)
    expires_at = Column(DateTime, nullable=True)
    is_compressed = Column(Boolean, default=False)
    compressed_from = Column(ARRAY(UUID(as_uuid=True)), default=[])
    source_task_id = Column(UUID(as_uuid=True), ForeignKey("tasks.id"), nullable=True)
    created_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    __table_args__ = (
        Index("idx_memories_category", "category"),
        Index("idx_memories_importance", "importance_score"),
        Index("idx_memories_created_at", "created_at"),
        Index("idx_memories_expires_at", "expires_at"),
    )


class Approval(Base):
    __tablename__ = "approvals"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    task_id = Column(UUID(as_uuid=True), ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False)
    step_index = Column(Integer, nullable=True)
    action = Column(Text, nullable=False)
    tool = Column(String(50), nullable=False)
    risk_level = Column(SAEnum(RiskLevel), nullable=False)
    details = Column(JSONB, default={})
    decision = Column(String(20), nullable=True)
    decision_reason = Column(Text, nullable=True)
    decided_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    expires_at = Column(DateTime, nullable=False)
    decided_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    task = relationship("Task", back_populates="approvals")

    __table_args__ = (
        Index("idx_approvals_task_id", "task_id"),
        Index("idx_approvals_decision", "decision"),
        Index("idx_approvals_expires_at", "expires_at"),
    )


class User(Base):
    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    username = Column(String(100), unique=True, nullable=False)
    email = Column(String(255), unique=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role = Column(SAEnum(UserRole), default=UserRole.VIEWER, nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    api_keys = relationship("APIKey", back_populates="user", cascade="all, delete-orphan")

    __table_args__ = (
        Index("idx_users_username", "username"),
        Index("idx_users_email", "email"),
    )


class APIKey(Base):
    __tablename__ = "api_keys"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    key_hash = Column(String(255), unique=True, nullable=False)
    name = Column(String(100), nullable=False)
    permissions = Column(ARRAY(String), default=[])
    is_active = Column(Boolean, default=True)
    last_used_at = Column(DateTime, nullable=True)
    expires_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="api_keys")

    __table_args__ = (
        Index("idx_api_keys_user_id", "user_id"),
        Index("idx_api_keys_key_hash", "key_hash"),
    )


class LLMUsage(Base):
    __tablename__ = "llm_usage"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    task_id = Column(UUID(as_uuid=True), ForeignKey("tasks.id"), nullable=True)
    provider = Column(String(50), nullable=False)
    model = Column(String(100), nullable=False)
    input_tokens = Column(Integer, default=0)
    output_tokens = Column(Integer, default=0)
    total_tokens = Column(Integer, default=0)
    cost_usd = Column(Float, default=0.0)
    duration_ms = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (
        Index("idx_llm_usage_task_id", "task_id"),
        Index("idx_llm_usage_provider", "provider"),
        Index("idx_llm_usage_created_at", "created_at"),
    )
