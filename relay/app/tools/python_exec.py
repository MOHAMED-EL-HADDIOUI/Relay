from __future__ import annotations

import asyncio
import os
import re
import tempfile
import weakref

import structlog

from app.config import get_settings
from app.models.schemas import ToolType
from app.sandbox.docker_sandbox import DockerSandbox

logger = structlog.get_logger("relay.tools.python_exec")

_MAX_CODE_CHARS = 100_000
_MAX_PARALLEL_EXECS = 4

# Modules that can escape a process boundary or touch the host. Blocking these
# in the local execution path is defense-in-depth; the Docker sandbox remains
# the primary containment for untrusted code.
_BANNED_MODULES = (
    "os",
    "sys",
    "subprocess",
    "socket",
    "ctypes",
    "shutil",
    "pathlib",
    "importlib",
    "pickle",
    "marshal",
    "shelve",
    "pty",
    "pwd",
    "grp",
    "fcntl",
    "signal",
    "multiprocessing",
    "urllib",
    "requests",
    "httpx",
    "aiohttp",
    "http.client",
    "http.server",
    "webbrowser",
    "sqlite3",
    "socketserver",
    "xmlrpc",
    "asyncio.subprocess",
    "tempfile",
    "shlex",
)
_IMPORT_RE = re.compile(
    r"^\s*(?:from\s+([\w.]+)\s+import|import\s+([\w.]+(?:\s*,\s*[\w.]+)*))",
    re.MULTILINE,
)
_DYNAMIC_IMPORT_RE = re.compile(
    r"(?:importlib\.|__import__\s*\(\s*[\"'])",
)
# Builtins that can evaluate or compile arbitrary code strings, bypassing the
# static import deny-list entirely.
_EXEC_CALL_RE = re.compile(
    r"(?<![\w.])eval\s*\(|(?<![\w.])exec\s*\(|(?<![\w.])compile\s*\(|execfile\s*\(",
)


def _check_safe_code(code: str) -> str | None:
    """Return an error message if the code is unsafe, else None."""
    if len(code) > _MAX_CODE_CHARS:
        return f"Code exceeds maximum length of {_MAX_CODE_CHARS} characters"
    if _DYNAMIC_IMPORT_RE.search(code):
        return "Dynamic imports are not permitted"
    if _EXEC_CALL_RE.search(code):
        return "eval/exec/compile are not permitted"
    for match in _IMPORT_RE.finditer(code):
        from_module: str | None = match.group(1)
        imported: str | None = match.group(2)
        modules = [from_module] if from_module else (imported or "").split(",")
        for module in modules:
            dotted = module.strip().lower()
            root = dotted.split(".")[0] if dotted else ""
            # Compare both the full dotted module path (e.g. ``asyncio.subprocess``,
            # ``http.client``) and the top-level package, so dotted imports of a
            # banned module cannot slip past the deny-list.
            if root in _BANNED_MODULES or dotted in _BANNED_MODULES:
                return f"Module '{dotted or root}' is not permitted"
    return None


_SEMAPHORES: weakref.WeakKeyDictionary[asyncio.AbstractEventLoop, asyncio.Semaphore] = weakref.WeakKeyDictionary()


def _semaphore() -> asyncio.Semaphore:
    loop = asyncio.get_running_loop()
    sem = _SEMAPHORES.get(loop)
    if sem is None:
        sem = asyncio.Semaphore(_MAX_PARALLEL_EXECS)
        _SEMAPHORES[loop] = sem
    return sem


class PythonExecTool:
    """Python code execution tool.

    Execution is routed through the Docker sandbox when available. The
    unsandboxed host path is only used in ``auto``/``local`` modes and is
    additionally guarded by an import deny-list and size limits.
    """

    tool_type = ToolType.PYTHON_EXEC

    def __init__(self, timeout: int = 30, sandbox_mode: str | None = None) -> None:
        self._timeout = timeout
        self._sandbox_mode = sandbox_mode or get_settings().CODE_EXECUTION_SANDBOX_MODE

    async def execute(self, code: str) -> dict:
        """Execute Python code. Returns stdout/stderr."""
        guard_error = _check_safe_code(code)
        if guard_error:
            return {"status": "error", "error": guard_error}

        mode = self._sandbox_mode
        if mode not in ("docker", "auto", "local"):
            return {"status": "error", "error": f"Unknown sandbox mode: {mode}"}
        if mode == "local" and not get_settings().ALLOW_UNSANDBOXED_EXECUTION:
            return {
                "status": "error",
                "error": "Local unsandboxed execution is disabled",
            }

        sem = _semaphore()
        try:
            await asyncio.wait_for(sem.acquire(), timeout=self._timeout)
        except TimeoutError:
            return {"status": "error", "error": "Code execution capacity reached"}
        try:
            if mode in ("docker", "auto"):
                sandbox = DockerSandbox(timeout=self._timeout)
                result = await sandbox.execute(code)
                if result["status"] != "success":
                    # Fail closed: never fall back to an unsandboxed host subprocess,
                    # even in "auto" mode. "auto" only differs from "docker" in
                    # accepting either sandbox mode when Docker is present.
                    logger.warning("python_exec_sandbox_refused", reason=result.get("error", "unknown"))
                    return result
                return result

            # Explicit "local" mode: unsandboxed subprocess (dev only, never prod).
            return await self._execute_local(code)
        except Exception as e:
            return {"status": "error", "error": str(e)}
        finally:
            sem.release()

    async def _execute_local(self, code: str) -> dict:
        """Run code in a bare subprocess. Dev-only path; see docs."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False, encoding="utf-8") as f:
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
                return {
                    "status": "error",
                    "error": f"Code execution timed out after {self._timeout}s",
                }

            return {
                "status": "success" if proc.returncode == 0 else "error",
                "stdout": stdout.decode("utf-8", errors="replace"),
                "stderr": stderr.decode("utf-8", errors="replace"),
                "return_code": proc.returncode,
            }
        finally:
            os.unlink(temp_path)
