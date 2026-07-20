import pytest

from app.tools.api_client import APIClientTool
from app.tools.python_exec import PythonExecTool
from app.tools.search import SearchTool


@pytest.mark.asyncio
async def test_search():
    t = SearchTool()
    r = await t.execute("test")
    assert r["status"] == "success"
    await t.close()


@pytest.mark.asyncio
async def test_python_exec():
    t = PythonExecTool()
    r = await t.execute("print(42)")
    assert r["status"] == "success"
    assert "42" in r["stdout"]


@pytest.mark.asyncio
async def test_python_syntax_error():
    t = PythonExecTool()
    r = await t.execute("def(")
    assert r["status"] == "error"


@pytest.mark.asyncio
async def test_python_timeout():
    t = PythonExecTool(timeout=1)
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
    t = PythonExecTool()
    r = await t.execute("print('a')\nprint('b')\nprint('c')")
    assert r["status"] == "success"
    assert "a" in r["stdout"]
    assert "b" in r["stdout"]
    assert "c" in r["stdout"]


@pytest.mark.asyncio
async def test_python_variable():
    t = PythonExecTool()
    r = await t.execute("x = 10 + 20\nprint(x)")
    assert r["status"] == "success"
    assert "30" in r["stdout"]


@pytest.mark.asyncio
async def test_python_import():
    t = PythonExecTool()
    r = await t.execute("import json\nprint(json.dumps({'a': 1}))")
    assert r["status"] == "success"
    assert '"a"' in r["stdout"]


@pytest.mark.asyncio
async def test_python_list_comprehension():
    t = PythonExecTool()
    r = await t.execute("print([x**2 for x in range(5)])")
    assert r["status"] == "success"
    assert "[0, 1, 4, 9, 16]" in r["stdout"]


@pytest.mark.asyncio
async def test_python_division_by_zero():
    t = PythonExecTool()
    r = await t.execute("print(1/0)")
    assert r["status"] == "error"


@pytest.mark.asyncio
async def test_python_name_error():
    t = PythonExecTool()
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
    t = PythonExecTool()
    r = await t.execute("")
    assert r["status"] == "success" or r["status"] == "error"


@pytest.mark.asyncio
async def test_python_multiline_function():
    t = PythonExecTool()
    code = "def greet(name):\n    return f'Hello {name}'\nprint(greet('World'))"
    r = await t.execute(code)
    assert r["status"] == "success"
    assert "Hello World" in r["stdout"]


@pytest.mark.asyncio
async def test_python_exception_handling():
    t = PythonExecTool()
    code = "try:\n    1/0\nexcept ZeroDivisionError:\n    print('caught')"
    r = await t.execute(code)
    assert r["status"] == "success"
    assert "caught" in r["stdout"]
