import pytest
import asyncio
from unittest.mock import AsyncMock, patch, MagicMock
from app.tools.api_client import APIClientTool


@pytest.mark.asyncio
async def test_api_client_unsupported_method():
    t = APIClientTool()
    r = await t.execute("https://example.com", method="PATCH")
    assert r["status"] == "error"
    assert "Unsupported method" in r["error"]
    await t.close()


@pytest.mark.asyncio
async def test_api_client_network_error():
    t = APIClientTool()
    r = await t.execute("http://localhost:19999/nonexistent")
    assert r["status"] == "error"
    await t.close()


@pytest.mark.asyncio
async def test_api_client_post():
    t = APIClientTool()
    r = await t.execute("http://localhost:19999/post", method="POST", payload={"key": "value"})
    assert r["status"] == "error"  # connection refused
    await t.close()


@pytest.mark.asyncio
async def test_api_client_put():
    t = APIClientTool()
    r = await t.execute("http://localhost:19999/put", method="PUT", payload={"key": "val"})
    assert r["status"] == "error"
    await t.close()


@pytest.mark.asyncio
async def test_api_client_delete():
    t = APIClientTool()
    r = await t.execute("http://localhost:19999/delete", method="DELETE")
    assert r["status"] == "error"
    await t.close()
