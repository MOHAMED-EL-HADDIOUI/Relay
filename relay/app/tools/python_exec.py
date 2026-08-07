from __future__ import annotations

import asyncio
import os
import re
import tempfile

import structlog

from app.config import get_settings
from app.models.schemas import ToolType
from app.sandbox.docker_sandbox import DockerSandbox

logger = structlog.get_logger("relay.tools.python_exec")

_MAX_CODE_CHARS = 100_000

# Modules that can escape a process boundary or touch the host. Blocking these
# in the local execution path is defense-in-depth; the Docker sandbox remains
# the primary containment for untrusted code.
_BANNED_MODULES = (
    "os", "sys", "subprocess", "socket", "ctypes", "shutil", "pathlib",
    "importlib", "pickle", "marshal", "shelve", "pty", "pwd", "grp", "fcntl",
    "signal", "multiprocessing", "urllib", "requests", "httpx", "aiohttp",
    "http.client", "webbrowser", "sqlite3", "socketserver", "xmlrpc",
    "asyncio.subprocess", "tempfile", "shlex",
)
_IMPORT_RE = re.compile(
    r"^\s*(?:from\s+([\w.]+)\s+import|import\s+([\w.]+))",
    re.MULTILINE,
)
_DYNAMIC_IMPORT_RE = re.compile(
    r"(?:importlib\.|__import__\s*\(\s*[\"'])",
)


def _check_safe_code(code: str) -> str | None:
    """Return an error message if the code is unsafe, else None."""
    if len(code) > _MAX_CODE_CHARS:
        return f"Code exceeds maximum length of {_MAX_CODE_CHARS} characters"
    if _DYNAMIC_IMPORT_RE.search(code):
        return "Dynamic imports are not permitted"
    for match in _IMPORT_RE.finditer(code):
        module = (match.group(1) or match.group(2) or "").split(".")[0].lower()
        if module in _BANNED_MODULES:
            return f"Module '{module}' is not permitted"
    return None


class PythonExecTool:
    """Python code execution tool.

    Execution is routed through the Docker sandbox when available. The
    unsandboxed host path is only used in ``auto``/``local`` modes and is
    additionally guarded by an import deny-list and size limits.
    """

    tool_type = ToolType.PYTHON_EXEC

    def __init__(self, timeout: int = 30) -> None:
        self._timeout = timeout
        self._settings = get_settings()

    async def execute(self, code: str) -> dict:
        """Execute Python code. Returns stdout/stderr."""
        guard_error = _check_safe_code(code)
        if guard_error:
            return {"status": "error", "error": guard_error}

        mode = self._settings.CODE_EXECUTION_SANDBOX_MODE
        if mode in ("docker", "auto"):
            sandbox = DockerSandbox(timeout=self._timeout)
            result = await sandbox.execute(code)
            if result["status"] == "success" or mode == "docker":
                return result
            logger.warning("python_exec_fallback_to_host", reason=result.get("error", "docker unavailable"))

        # "auto" fallback or explicit "local": unsandboxed subprocess (dev only).
        return await self._execute_local(code)

    async def _execute_local(self, code: str) -> dict:
        """Run code in a bare subprocess. Dev-only path; see docs."""
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".py", delete=False, encoding="utf-8"
        ) as f:
            f.write(code)
            temp_path = f.name

        try:
            proc = await asyncio.create_subprocess_exec(
                "python", temp_path,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )

            try:
                stdout, stderr = await asyncio.wait_for(
                    proc.communicate(), timeout=self._timeout
                )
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
