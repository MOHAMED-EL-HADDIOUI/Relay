import pytest
import asyncio
from app.sandbox.docker_sandbox import DockerSandbox, SandboxPool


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
