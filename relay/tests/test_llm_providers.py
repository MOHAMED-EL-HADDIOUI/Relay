import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.llm.base import LLMMessage, LLMResponse
from app.llm.manager import LLMManager
from app.llm.providers import PRICING, ClaudeProvider, OpenAIProvider


def test_pricing_table():
    assert "claude-sonnet-4-20250514" in PRICING
    assert "gpt-4o" in PRICING
    assert "gpt-4o-mini" in PRICING
    assert len(PRICING) >= 5


def test_claude_provider_name():
    p = ClaudeProvider()
    assert p.name == "claude"
    assert p.default_model is not None


def test_openai_provider_name():
    p = OpenAIProvider()
    assert p.name == "openai"
    assert p.default_model is not None


def test_claude_estimate_cost():
    p = ClaudeProvider()
    cost = p.estimate_cost(1000, 500, "claude-sonnet-4-20250514")
    assert cost > 0
    assert cost < 1.0


def test_openai_estimate_cost():
    p = OpenAIProvider()
    cost = p.estimate_cost(1000, 500, "gpt-4o")
    assert cost > 0
    assert cost < 1.0


def test_estimate_cost_unknown_model():
    p = ClaudeProvider()
    cost = p.estimate_cost(1000, 1000, "unknown-model")
    assert cost >= 0


def test_openai_estimate_cost_unknown_model():
    p = OpenAIProvider()
    cost = p.estimate_cost(1000, 1000, "unknown-model")
    assert cost >= 0


@pytest.mark.asyncio
async def test_claude_generate_mocked():
    p = ClaudeProvider()
    mock_response = MagicMock()
    mock_response.raise_for_status = MagicMock()
    mock_response.json.return_value = {
        "content": [{"type": "text", "text": "Hello from Claude"}],
        "usage": {"input_tokens": 10, "output_tokens": 20},
        "stop_reason": "end_turn",
    }
    p._client = AsyncMock()
    p._client.post = AsyncMock(return_value=mock_response)
    p._client.aclose = AsyncMock()

    msgs = [LLMMessage(role="user", content="Hi")]
    resp = await p.generate(msgs)
    assert resp.content == "Hello from Claude"
    assert resp.provider == "claude"
    assert resp.input_tokens == 10
    assert resp.output_tokens == 20


@pytest.mark.asyncio
async def test_claude_generate_with_system():
    p = ClaudeProvider()
    mock_response = MagicMock()
    mock_response.raise_for_status = MagicMock()
    mock_response.json.return_value = {
        "content": [{"type": "text", "text": "OK"}],
        "usage": {"input_tokens": 5, "output_tokens": 5},
        "stop_reason": "end_turn",
    }
    p._client = AsyncMock()
    p._client.post = AsyncMock(return_value=mock_response)

    msgs = [LLMMessage(role="system", content="Be helpful"), LLMMessage(role="user", content="Hi")]
    resp = await p.generate(msgs)
    assert resp.content == "OK"
    call_args = p._client.post.call_args
    payload = (
        call_args.kwargs.get("json") or call_args[1].get("json") or call_args[0][1]
        if len(call_args[0]) > 1
        else call_args.kwargs.get("json")
    )
    assert "system" in payload


@pytest.mark.asyncio
async def test_claude_generate_tool_use():
    p = ClaudeProvider()
    mock_response = MagicMock()
    mock_response.raise_for_status = MagicMock()
    mock_response.json.return_value = {
        "content": [
            {"type": "text", "text": "Let me search"},
            {"type": "tool_use", "id": "tc-1", "name": "search", "input": {"query": "test"}},
        ],
        "usage": {"input_tokens": 10, "output_tokens": 30},
        "stop_reason": "tool_use",
    }
    p._client = AsyncMock()
    p._client.post = AsyncMock(return_value=mock_response)

    msgs = [LLMMessage(role="user", content="Search for test")]
    resp = await p.generate(msgs)
    assert len(resp.tool_calls) == 1
    assert resp.tool_calls[0]["name"] == "search"


@pytest.mark.asyncio
async def test_openai_generate_mocked():
    p = OpenAIProvider()
    mock_response = MagicMock()
    mock_response.raise_for_status = MagicMock()
    mock_response.json.return_value = {
        "choices": [{"message": {"content": "Hello from OpenAI"}, "finish_reason": "stop"}],
        "usage": {"prompt_tokens": 10, "completion_tokens": 15, "total_tokens": 25},
    }
    p._client = AsyncMock()
    p._client.post = AsyncMock(return_value=mock_response)

    msgs = [LLMMessage(role="user", content="Hi")]
    resp = await p.generate(msgs)
    assert resp.content == "Hello from OpenAI"
    assert resp.provider == "openai"
    assert resp.input_tokens == 10
    assert resp.output_tokens == 15


@pytest.mark.asyncio
async def test_openai_tool_call_mocked():
    p = OpenAIProvider()
    mock_response = MagicMock()
    mock_response.raise_for_status = MagicMock()
    mock_response.json.return_value = {
        "choices": [
            {
                "message": {
                    "content": "",
                    "tool_calls": [
                        {
                            "id": "tc-1",
                            "function": {"name": "search", "arguments": json.dumps({"query": "test"})},
                        }
                    ],
                },
                "finish_reason": "tool_calls",
            }
        ],
        "usage": {"prompt_tokens": 10, "completion_tokens": 20, "total_tokens": 30},
    }
    p._client = AsyncMock()
    p._client.post = AsyncMock(return_value=mock_response)

    msgs = [LLMMessage(role="user", content="Search")]
    resp = await p.tool_call(msgs, tools=[{"type": "function", "function": {"name": "search"}}])
    assert len(resp.tool_calls) == 1
    assert resp.tool_calls[0]["name"] == "search"
    assert resp.tool_calls[0]["arguments"]["query"] == "test"


@pytest.mark.asyncio
async def test_claude_tool_call_mocked():
    p = ClaudeProvider()
    mock_response = MagicMock()
    mock_response.raise_for_status = MagicMock()
    mock_response.json.return_value = {
        "content": [
            {"type": "tool_use", "id": "tc-2", "name": "database", "input": {"query": "SELECT"}},
        ],
        "usage": {"input_tokens": 10, "output_tokens": 15},
        "stop_reason": "tool_use",
    }
    p._client = AsyncMock()
    p._client.post = AsyncMock(return_value=mock_response)

    msgs = [LLMMessage(role="user", content="Query DB")]
    resp = await p.tool_call(msgs, tools=[{"name": "database"}])
    assert len(resp.tool_calls) == 1
    assert resp.tool_calls[0]["name"] == "database"


@pytest.mark.asyncio
async def test_llm_manager_no_providers():
    with patch("app.llm.manager.settings") as mock_settings:
        mock_settings.CLAUDE_API_KEY = ""
        mock_settings.OPENAI_API_KEY = ""
        mock_settings.LLM_PROVIDER = "claude"
        mgr = LLMManager()
        with pytest.raises(RuntimeError, match="No LLM providers"):
            mgr.get_provider()


def test_llm_manager_get_fallback_chain():
    with patch("app.llm.manager.settings") as mock_settings:
        mock_settings.LLM_PROVIDER = "claude"
        mock_settings.CLAUDE_API_KEY = "test-key"
        mock_settings.OPENAI_API_KEY = ""
        mgr = LLMManager()
        chain = mgr.get_fallback_chain()
        assert len(chain) >= 1
        assert chain[0].name == "claude"


def test_llm_manager_get_usage_stats():
    mgr = LLMManager()
    stats = mgr.get_usage_stats()
    assert "total_tokens" in stats
    assert "total_cost_usd" in stats
    assert "calls" in stats
    assert "by_provider" in stats


def test_llm_manager_usage_by_provider_empty():
    mgr = LLMManager()
    result = mgr._usage_by_provider()
    assert result == {}


@pytest.mark.asyncio
async def test_llm_manager_generate_success():
    mgr = LLMManager()
    mock_provider = MagicMock()
    mock_provider.name = "test"
    mock_provider.generate = AsyncMock(
        return_value=LLMResponse(
            content="test",
            model="test",
            provider="test",
            input_tokens=10,
            output_tokens=10,
            total_tokens=20,
        )
    )
    mock_provider.estimate_cost.return_value = 0.001
    mgr._providers = {"test": mock_provider}

    msgs = [LLMMessage(role="user", content="Hi")]
    resp = await mgr.generate(msgs, provider="test")
    assert resp.content == "test"
    assert len(mgr._usage_log) == 1


@pytest.mark.asyncio
async def test_llm_manager_generate_all_fail():
    mgr = LLMManager()
    failing_provider = MagicMock()
    failing_provider.name = "fail"
    failing_provider.generate = AsyncMock(side_effect=RuntimeError("API error"))

    mgr._providers = {"fail": failing_provider}

    with pytest.raises(RuntimeError, match="All LLM providers failed"):
        await mgr.generate([LLMMessage(role="user", content="Hi")])


@pytest.mark.asyncio
async def test_llm_manager_tool_call_fallback():
    mgr = LLMManager()
    p1 = MagicMock()
    p1.name = "p1"
    p1.tool_call = AsyncMock(side_effect=RuntimeError("fail"))
    p1.estimate_cost.return_value = 0

    p2 = MagicMock()
    p2.name = "p2"
    p2.tool_call = AsyncMock(
        return_value=LLMResponse(
            content="ok",
            model="m",
            provider="p2",
            total_tokens=10,
        )
    )
    p2.estimate_cost.return_value = 0

    mgr._providers = {"p1": p1, "p2": p2}

    resp = await mgr.tool_call([LLMMessage(role="user", content="Hi")], tools=[], provider="p1")
    assert resp.content == "ok"


@pytest.mark.asyncio
async def test_llm_manager_close():
    mgr = LLMManager()
    mock_provider = MagicMock()
    mock_provider.close = AsyncMock()
    mgr._providers = {"test": mock_provider}
    await mgr.close()
    mock_provider.close.assert_called_once()


@pytest.mark.asyncio
async def test_claude_close():
    p = ClaudeProvider()
    p._client = AsyncMock()
    await p.close()
    p._client.aclose.assert_called_once()
