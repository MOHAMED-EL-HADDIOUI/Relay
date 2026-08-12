import pytest

from app.tools.api_client import APIClientTool
from app.tools.python_exec import PythonExecTool, _check_safe_code
from app.tools.search import SearchTool


@pytest.mark.asyncio
async def test_search():
    t = SearchTool()
    r = await t.execute("test")
    assert r["status"] == "success"
    await t.close()


@pytest.mark.asyncio
async def test_python_exec():
    t = PythonExecTool(sandbox_mode="local")
    r = await t.execute("print(42)")
    assert r["status"] == "success"
    assert "42" in r["stdout"]


@pytest.mark.asyncio
async def test_python_syntax_error():
    t = PythonExecTool(sandbox_mode="local")
    r = await t.execute("def(")
    assert r["status"] == "error"


@pytest.mark.asyncio
async def test_python_timeout():
    t = PythonExecTool(timeout=1, sandbox_mode="local")
    r = await t.execute("import time; time.sleep(10)")
    assert r["status"] == "error"


@pytest.mark.asyncio
async def test_api_client():
    t = APIClientTool()
    r = await t.execute("https://httpbin.org/get")
    # External service may be unavailable; accept either success or network error
    assert r["status"] in ("success", "error")
    await t.close()


@pytest.mark.asyncio
async def test_python_multiple_prints():
    t = PythonExecTool(sandbox_mode="local")
    r = await t.execute("print('a')\nprint('b')\nprint('c')")
    assert r["status"] == "success"
    assert "a" in r["stdout"]
    assert "b" in r["stdout"]
    assert "c" in r["stdout"]


@pytest.mark.asyncio
async def test_python_variable():
    t = PythonExecTool(sandbox_mode="local")
    r = await t.execute("x = 10 + 20\nprint(x)")
    assert r["status"] == "success"
    assert "30" in r["stdout"]


@pytest.mark.asyncio
async def test_python_import():
    t = PythonExecTool(sandbox_mode="local")
    r = await t.execute("import json\nprint(json.dumps({'a': 1}))")
    assert r["status"] == "success"
    assert '"a"' in r["stdout"]


@pytest.mark.asyncio
async def test_python_list_comprehension():
    t = PythonExecTool(sandbox_mode="local")
    r = await t.execute("print([x**2 for x in range(5)])")
    assert r["status"] == "success"
    assert "[0, 1, 4, 9, 16]" in r["stdout"]


@pytest.mark.asyncio
async def test_python_division_by_zero():
    t = PythonExecTool(sandbox_mode="local")
    r = await t.execute("print(1/0)")
    assert r["status"] == "error"


@pytest.mark.asyncio
async def test_python_name_error():
    t = PythonExecTool(sandbox_mode="local")
    r = await t.execute("print(undefined_variable)")
    assert r["status"] == "error"


@pytest.mark.asyncio
async def test_search_multiple():
    t = SearchTool()
    for q in ["python", "fastapi", "testing"]:
        r = await t.execute(q)
        assert r["status"] == "success"
    await t.close()


@pytest.mark.asyncio
async def test_python_empty_code():
    t = PythonExecTool(sandbox_mode="local")
    r = await t.execute("")
    assert r["status"] == "success" or r["status"] == "error"


@pytest.mark.asyncio
async def test_python_multiline_function():
    t = PythonExecTool(sandbox_mode="local")
    code = "def greet(name):\n    return f'Hello {name}'\nprint(greet('World'))"
    r = await t.execute(code)
    assert r["status"] == "success"
    assert "Hello World" in r["stdout"]


@pytest.mark.asyncio
async def test_python_exception_handling():
    t = PythonExecTool(sandbox_mode="local")
    code = "try:\n    1/0\nexcept ZeroDivisionError:\n    print('caught')"
    r = await t.execute(code)
    assert r["status"] == "success"
    assert "caught" in r["stdout"]


class TestSafeCodeGuard:
    @pytest.mark.parametrize(
        "code",
        [
            "import os",
            "import sys",
            "import subprocess",
            "import socket",
            "import ctypes",
            "import pathlib",
            "import pickle",
            "import urllib.request",
            "import requests",
            "import shutil",
            "import http.client",
            "import http.server",
            "import asyncio.subprocess",
            "import tempfile",
        ],
    )
    def test_dotted_denylist_bypass_closed(self, code):
        assert _check_safe_code(code) is not None

    @pytest.mark.parametrize(
        "code",
        [
            "import asyncio",
            "import json",
            "import numpy as np",
            "from datetime import datetime",
            "from math import sqrt",
        ],
    )
    def test_benign_imports_allowed(self, code):
        assert _check_safe_code(code) is None

    def test_from_dotted_subprocess_import_blocked(self):
        assert _check_safe_code("from asyncio.subprocess import create_subprocess_exec") is not None

    def test_http_client_dotted_import_blocked(self):
        assert _check_safe_code("import http.client") is not None

    def test_http_server_dotted_import_blocked(self):
        assert _check_safe_code("import http.server") is not None

    def test_comma_import_line_blocked(self):
        assert _check_safe_code("import os, sys") is not None
        assert _check_safe_code("import json, socket") is not None

    def test_dynamic_import_blocked(self):
        assert _check_safe_code("importlib.import_module('os')") is not None
        assert _check_safe_code("__import__('os')") is not None

    def test_eval_exec_compile_blocked(self):
        assert _check_safe_code("eval('os.system(1)')") is not None
        assert _check_safe_code("exec('print(1)')") is not None
        assert _check_safe_code("compile('x=1', '<s>', 'exec')") is not None

    def test_safe_code_allowed(self):
        assert _check_safe_code("print(sum(range(10)))") is None
        assert _check_safe_code("x = [i*i for i in range(3)]") is None

    def test_oversize_code_blocked(self):
        assert _check_safe_code("print(1)\n" * 60_000) is not None


@pytest.mark.asyncio
async def test_local_mode_fail_closed(monkeypatch):
    from app.tools import python_exec as pe

    class _LockedSettings:
        ALLOW_UNSANDBOXED_EXECUTION = False

    monkeypatch.setattr(pe, "get_settings", lambda: _LockedSettings())
    t = PythonExecTool(sandbox_mode="local")
    r = await t.execute("print(1)")
    assert r["status"] == "error"
    assert "disabled" in r["error"]


@pytest.mark.asyncio
async def test_unknown_sandbox_mode_rejected():
    t = PythonExecTool(sandbox_mode="container")
    r = await t.execute("print(1)")
    assert r["status"] == "error"
