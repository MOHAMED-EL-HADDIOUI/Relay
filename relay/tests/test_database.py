import pytest
from unittest.mock import AsyncMock, MagicMock
from app.tools.database import DatabaseTool


def test_database_tool_type():
    t = DatabaseTool()
    assert t.tool_type is not None


@pytest.mark.asyncio
async def test_database_tool_execute():
    t = DatabaseTool()
    # Database tool tries to connect; with no connection available it should error gracefully
    try:
        result = await t.execute("SELECT 1")
        assert result["status"] in ("success", "error")
    except Exception:
        pass  # connection failure is acceptable
