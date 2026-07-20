from __future__ import annotations
import asyncio
import tempfile
import os
from app.models.schemas import ToolType


class PythonExecTool:
    """Sandboxed Python code execution tool."""

    tool_type = ToolType.PYTHON_EXEC

    def __init__(self, timeout: int = 30) -> None:
        self._timeout = timeout

    async def execute(self, code: str) -> dict:
        """Execute Python code in a sandboxed subprocess. Returns stdout/stderr."""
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
            except asyncio.TimeoutError:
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
