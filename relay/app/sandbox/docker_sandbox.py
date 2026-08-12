from __future__ import annotations

import asyncio
import os
import uuid
import weakref
from typing import Any

import structlog

logger = structlog.get_logger("relay.sandbox")

# Global cap on concurrent containerized executions across all SandboxPool
# instances, per event loop. Per-pool limits would not bound a fleet of pools.
_GLOBAL_MAX_CONCURRENT = 8
_GLOBAL_SEMAPHORES: weakref.WeakKeyDictionary[asyncio.AbstractEventLoop, asyncio.Semaphore] = (
    weakref.WeakKeyDictionary()
)


def _global_semaphore() -> asyncio.Semaphore:
    loop = asyncio.get_event_loop()
    sem = _GLOBAL_SEMAPHORES.get(loop)
    if sem is None:
        sem = asyncio.Semaphore(_GLOBAL_MAX_CONCURRENT)
        _GLOBAL_SEMAPHORES[loop] = sem
    return sem


class DockerSandbox:
    """Sandboxed Python code execution using Docker containers."""

    def __init__(
        self,
        cpu_limit: str = "0.5",
        memory_limit: str = "256m",
        timeout: int = 30,
        network_enabled: bool = False,
    ) -> None:
        self._cpu_limit = cpu_limit
        self._memory_limit = memory_limit
        self._timeout = timeout
        self._network_enabled = network_enabled

    async def execute(self, code: str) -> dict[str, Any]:
        container_name = f"relay-sandbox-{uuid.uuid4().hex[:12]}"

        docker_cmd = [
            "docker",
            "run",
            "--name",
            container_name,
            "--rm",
            "--cpu",
            self._cpu_limit,
            "--memory",
            self._memory_limit,
            "--pids-limit",
            "64",
            "--cap-drop",
            "ALL",
            "--security-opt",
            "no-new-privileges",
            "--network",
            "none" if not self._network_enabled else "bridge",
            "--read-only",
            "--tmpfs",
            "/tmp:size=64m",  # nosec B108 - container-internal /tmp, not host
            "-v",
            f"{self._get_code_dir(code)}:/code/script.py:ro",
            "python:3.12-slim",
            "python",
            "/code/script.py",
        ]

        try:
            proc = await asyncio.create_subprocess_exec(
                *docker_cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )

            try:
                stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=self._timeout)
            except TimeoutError:
                proc.kill()
                await self._cleanup_container(container_name)
                return {
                    "status": "error",
                    "error": f"Execution timed out after {self._timeout}s",
                }

            return {
                "status": "success" if proc.returncode == 0 else "error",
                "stdout": stdout.decode("utf-8", errors="replace"),
                "stderr": stderr.decode("utf-8", errors="replace"),
                "return_code": proc.returncode,
            }

        except FileNotFoundError:
            # Fail closed: never silently execute untrusted code on the host.
            return {
                "status": "error",
                "error": "Docker sandbox unavailable (docker binary not found); execution refused. "
                "Run the API in an environment with Docker, or use the explicit "
                "`_fallback_execute` only for development.",
            }
        except Exception as e:
            return {"status": "error", "error": str(e)}
        finally:
            await self._cleanup_container(container_name)

    def _get_code_dir(self, code: str) -> str:
        import tempfile

        tmp_dir = tempfile.mkdtemp(prefix="relay-sandbox-")  # nosec B108
        script_path = os.path.join(tmp_dir, "script.py")
        with open(script_path, "w") as f:
            f.write(code)
        return tmp_dir

    async def _cleanup_container(self, container_name: str) -> None:
        try:
            proc = await asyncio.create_subprocess_exec(
                "docker",
                "rm",
                "-f",
                container_name,
                stdout=asyncio.subprocess.DEVNULL,
                stderr=asyncio.subprocess.DEVNULL,
            )
            await proc.wait()
        except Exception:
            pass

    async def _fallback_execute(self, code: str) -> dict[str, Any]:
        import tempfile

        with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
            f.write(code)
            temp_path = f.name

        try:
            proc = await asyncio.create_subprocess_exec(
                "python",
                temp_path,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            try:
                stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=self._timeout)
            except TimeoutError:
                proc.kill()
                return {"status": "error", "error": f"Timed out after {self._timeout}s"}

            return {
                "status": "success" if proc.returncode == 0 else "error",
                "stdout": stdout.decode("utf-8", errors="replace"),
                "stderr": stderr.decode("utf-8", errors="replace"),
                "return_code": proc.returncode,
            }
        finally:
            os.unlink(temp_path)


class SandboxPool:
    """Pool of sandbox containers for concurrent execution."""

    def __init__(self, max_concurrent: int = 10) -> None:
        self._semaphore = asyncio.Semaphore(max_concurrent)
        self._active: dict[str, DockerSandbox] = {}

    async def execute(self, code: str, **kwargs: Any) -> dict[str, Any]:
        async with self._semaphore, _global_semaphore():
            sandbox = DockerSandbox(**kwargs)
            return await sandbox.execute(code)
