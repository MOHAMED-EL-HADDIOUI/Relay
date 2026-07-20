import pytest
from app.reliability.checkpoint import CheckpointManager
from app.reliability.circuit_breaker import CircuitBreaker, CircuitBreakerRegistry, CircuitState
from app.reliability.idempotency import IdempotencyGuard
import time


# === CheckpointManager ===

def test_checkpoint_save_and_load():
    cm = CheckpointManager()
    cp_id = cm.save("task-1", {"step": 1, "status": "running"})
    assert cp_id is not None
    state = cm.load_latest("task-1")
    assert state["step"] == 1


def test_checkpoint_load_nonexistent():
    cm = CheckpointManager()
    assert cm.load_latest("nonexistent") is None


def test_checkpoint_load_specific():
    cm = CheckpointManager()
    cp1 = cm.save("task-1", {"step": 1})
    cp2 = cm.save("task-1", {"step": 2})
    state = cm.load_checkpoint("task-1", cp1)
    assert state["step"] == 1
    state2 = cm.load_checkpoint("task-1", cp2)
    assert state2["step"] == 2


def test_checkpoint_list():
    cm = CheckpointManager()
    cm.save("task-1", {"step": 1})
    cm.save("task-1", {"step": 2})
    cps = cm.list_checkpoints("task-1")
    assert len(cps) == 2
    assert cps[0]["checkpoint_id"] is not None


def test_checkpoint_clear():
    cm = CheckpointManager()
    cm.save("task-1", {"step": 1})
    cm.save("task-1", {"step": 2})
    count = cm.clear("task-1")
    assert count == 2
    assert cm.load_latest("task-1") is None


def test_checkpoint_multiple_tasks():
    cm = CheckpointManager()
    cm.save("task-1", {"a": 1})
    cm.save("task-2", {"b": 2})
    assert cm.load_latest("task-1")["a"] == 1
    assert cm.load_latest("task-2")["b"] == 2


# === CircuitBreaker ===

def test_circuit_breaker_initial_state():
    cb = CircuitBreaker(name="test")
    assert cb.state == CircuitState.CLOSED
    assert cb.can_execute() is True


def test_circuit_breaker_records_failure():
    cb = CircuitBreaker(name="test", failure_threshold=3)
    cb.record_failure()
    cb.record_failure()
    assert cb.state == CircuitState.CLOSED
    cb.record_failure()
    assert cb.state == CircuitState.OPEN


def test_circuit_breaker_open_blocks():
    cb = CircuitBreaker(name="test", failure_threshold=1, recovery_timeout=10.0)
    cb.record_failure()
    assert cb.state == CircuitState.OPEN
    assert cb.can_execute() is False


def test_circuit_breaker_half_open():
    cb = CircuitBreaker(name="test", failure_threshold=1, recovery_timeout=0.1)
    cb.record_failure()
    assert cb.state == CircuitState.OPEN
    time.sleep(0.15)
    assert cb.can_execute() is True
    assert cb.state == CircuitState.HALF_OPEN


def test_circuit_breaker_half_open_success():
    cb = CircuitBreaker(name="test", failure_threshold=1, recovery_timeout=0.1, success_threshold=2)
    cb.record_failure()
    time.sleep(0.15)
    cb.can_execute()  # transitions to HALF_OPEN
    cb.record_success()
    assert cb.state == CircuitState.HALF_OPEN
    cb.record_success()
    assert cb.state == CircuitState.CLOSED


def test_circuit_breaker_reset():
    cb = CircuitBreaker(name="test", failure_threshold=1)
    cb.record_failure()
    assert cb.state == CircuitState.OPEN
    cb.reset()
    assert cb.state == CircuitState.CLOSED
    assert cb.failure_count == 0


def test_circuit_breaker_success_resets_count():
    cb = CircuitBreaker(name="test", failure_threshold=5)
    cb.record_failure()
    cb.record_failure()
    cb.record_success()
    assert cb.failure_count == 0


# === CircuitBreakerRegistry ===

def test_registry_get_or_create():
    reg = CircuitBreakerRegistry()
    cb = reg.get_or_create("test", failure_threshold=3)
    assert cb.name == "test"
    assert cb.failure_threshold == 3


def test_registry_returns_same():
    reg = CircuitBreakerRegistry()
    cb1 = reg.get_or_create("test")
    cb2 = reg.get_or_create("test")
    assert cb1 is cb2


def test_registry_get():
    reg = CircuitBreakerRegistry()
    reg.get_or_create("test")
    assert reg.get("test") is not None
    assert reg.get("nonexistent") is None


def test_registry_all_states():
    reg = CircuitBreakerRegistry()
    reg.get_or_create("a")
    reg.get_or_create("b")
    states = reg.all_states()
    assert "a" in states
    assert "b" in states
    assert states["a"] == "closed"


def test_registry_reset_all():
    reg = CircuitBreakerRegistry()
    cb = reg.get_or_create("test", failure_threshold=1)
    cb.record_failure()
    assert cb.state == CircuitState.OPEN
    reg.reset_all()
    assert cb.state == CircuitState.CLOSED


# === IdempotencyGuard ===

def test_idempotency_check_miss():
    ig = IdempotencyGuard()
    result = ig.check("op", {"a": 1})
    assert result is None


def test_idempotency_record_and_hit():
    ig = IdempotencyGuard()
    ig.record("op", {"a": 1}, {"result": "ok"})
    result = ig.check("op", {"a": 1})
    assert result is not None
    assert result["result"] == "ok"


def test_idempotency_different_params():
    ig = IdempotencyGuard()
    ig.record("op", {"a": 1}, {"result": "r1"})
    assert ig.check("op", {"a": 2}) is None
    assert ig.check("op", {"a": 1}) is not None


def test_idempotency_cleanup():
    ig = IdempotencyGuard(ttl_seconds=0)
    ig.record("op", {"a": 1}, {"result": "ok"})
    time.sleep(0.01)
    ig.cleanup()
    assert ig.size == 0


def test_idempotency_size():
    ig = IdempotencyGuard()
    assert ig.size == 0
    ig.record("op1", {"a": 1}, {"r": 1})
    ig.record("op2", {"b": 2}, {"r": 2})
    assert ig.size == 2
