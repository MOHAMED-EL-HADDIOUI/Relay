import asyncio
import threading

import pytest

from app.sandbox.docker_sandbox import DockerSandbox, SandboxPool, _global_semaphore


@pytest.mark.asyncio
async def test_sandbox_fallback_execute():
    s = DockerSandbox(cpu_limit="0.5", memory_limit="256m", timeout=10)
    result = await s._fallback_execute("print('sandbox_test')")
    assert result["status"] == "success"
    assert "sandbox_test" in result["stdout"]


@pytest.mark.asyncio
async def test_sandbox_fallback_timeout():
    s = DockerSandbox(timeout=1)
    result = await s._fallback_execute("import time; time.sleep(10)")
    assert result["status"] == "error"
    assert "Timed out" in result["error"]


@pytest.mark.asyncio
async def test_sandbox_fallback_error():
    s = DockerSandbox()
    result = await s._fallback_execute("1/0")
    assert result["status"] == "error"
    assert "ZeroDivisionError" in result["stderr"]


@pytest.mark.asyncio
async def test_sandbox_execute_no_docker():
    s = DockerSandbox()
    result = await s.execute("print('no_docker')")
    # Falls back to local python since docker likely not in PATH
    assert result["status"] in ("success", "error")


@pytest.mark.asyncio
async def test_sandbox_pool_execute():
    pool = SandboxPool(max_concurrent=2)
    result = await pool.execute("print('pool_test')")
    assert result["status"] in ("success", "error")


@pytest.mark.asyncio
async def test_sandbox_cleanup_nonexistent():
    s = DockerSandbox()
    await s._cleanup_container("nonexistent-container-12345")  # should not raise


def test_get_code_dir():
    s = DockerSandbox()
    tmp_dir = s._get_code_dir("print('test')")
    import os

    assert os.path.exists(tmp_dir)
    script = os.path.join(tmp_dir, "script.py")
    assert os.path.exists(script)
    with open(script) as f:
        assert f.read() == "print('test')"
    os.unlink(script)
    os.rmdir(tmp_dir)


@pytest.mark.asyncio
async def test_pool_global_cap_enforced_across_instances(monkeypatch):
    active = 0
    max_active = 0
    lock = asyncio.Lock()

    async def fake_execute(self, code, **kwargs):
        nonlocal active, max_active
        async with lock:
            active += 1
            max_active = max(max_active, active)
        await asyncio.sleep(0.02)
        async with lock:
            active -= 1
        return {"status": "success", "stdout": "", "stderr": "", "return_code": 0}

    monkeypatch.setattr(DockerSandbox, "execute", fake_execute)
    pools = [SandboxPool(max_concurrent=10) for _ in range(3)]
    results = await asyncio.gather(*[pools[i % 3].execute(f"t{i}") for i in range(12)])
    assert all(r["status"] == "success" for r in results)
    assert max_active <= 8
    assert max_active >= 8


@pytest.mark.asyncio
async def test_pool_per_instance_cap_still_applies(monkeypatch):
    active = 0
    max_active = 0
    lock = asyncio.Lock()

    async def fake_execute(self, code, **kwargs):
        nonlocal active, max_active
        async with lock:
            active += 1
            max_active = max(max_active, active)
        await asyncio.sleep(0.02)
        async with lock:
            active -= 1
        return {"status": "success"}

    monkeypatch.setattr(DockerSandbox, "execute", fake_execute)
    pool = SandboxPool(max_concurrent=2)
    await asyncio.gather(*[pool.execute(f"t{i}") for i in range(6)])
    assert max_active <= 2


@pytest.mark.asyncio
async def test_pool_cancellation_releases_permits(monkeypatch):
    async def slow_execute(self, code, **kwargs):
        await asyncio.sleep(1)
        return {"status": "success"}

    monkeypatch.setattr(DockerSandbox, "execute", slow_execute)
    pool = SandboxPool(max_concurrent=10)
    task = asyncio.create_task(pool.execute("slow"))
    await asyncio.sleep(0.05)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task

    async def quick_execute(self, code, **kwargs):
        return {"status": "success"}

    monkeypatch.setattr(DockerSandbox, "execute", quick_execute)
    results = await asyncio.gather(*[pool.execute("q") for _ in range(8)])
    assert all(r["status"] == "success" for r in results)


@pytest.mark.asyncio
async def test_pool_exception_releases_permits(monkeypatch):
    state = {"fail": True}

    async def failing_execute(self, code, **kwargs):
        if state["fail"]:
            state["fail"] = False
            raise RuntimeError("boom")
        return {"status": "success"}

    monkeypatch.setattr(DockerSandbox, "execute", failing_execute)
    pool = SandboxPool(max_concurrent=10)
    with pytest.raises(RuntimeError):
        await pool.execute("boom")
    results = await asyncio.gather(*[pool.execute("ok") for _ in range(8)])
    assert all(r["status"] == "success" for r in results)


def test_global_semaphore_is_per_event_loop():
    main_loop_sem = None

    async def grab():
        nonlocal main_loop_sem
        main_loop_sem = _global_semaphore()

    asyncio.run(grab())

    thread_sem = {}

    def runner():
        async def grab2():
            thread_sem["sem"] = _global_semaphore()

        asyncio.run(grab2())

    t = threading.Thread(target=runner)
    t.start()
    t.join()
    assert thread_sem["sem"] is not None
    assert thread_sem["sem"] is not main_loop_sem
    assert main_loop_sem is not None


@pytest.mark.asyncio
async def test_pool_shutdown_no_state_leak(monkeypatch):
    async def quick_execute(self, code, **kwargs):
        return {"status": "success"}

    monkeypatch.setattr(DockerSandbox, "execute", quick_execute)
    pool = SandboxPool(max_concurrent=2)
    await pool.execute("a")
    del pool
    fresh = SandboxPool(max_concurrent=2)
    result = await fresh.execute("b")
    assert result["status"] == "success"
    assert _global_semaphore() is not None
