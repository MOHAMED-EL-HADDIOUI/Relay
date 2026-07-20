import pytest
import asyncio
import json
from unittest.mock import AsyncMock, MagicMock, patch
from app.llm.providers import ClaudeProvider, OpenAIProvider
from app.llm.base import LLMMessage


@pytest.mark.asyncio
async def test_claude_stream():
    p = ClaudeProvider()

    class MockStream:
        def __init__(self):
            self._lines = [
                'data: {"type": "content_block_delta", "delta": {"type": "text_delta", "text": "Hello"}}',
                'data: {"type": "content_block_delta", "delta": {"type": "text_delta", "text": " World"}}',
            ]
            self._idx = 0

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        async def aiter_lines(self):
            for line in self._lines:
                yield line

    mock_client = MagicMock()
    mock_client.stream = MagicMock(return_value=MockStream())
    p._client = mock_client

    msgs = [LLMMessage(role="user", content="Hi")]
    chunks = []
    async for chunk in p.stream(msgs):
        chunks.append(chunk)
    assert "".join(chunks) == "Hello World"


@pytest.mark.asyncio
async def test_openai_stream():
    p = OpenAIProvider()

    class MockStream:
        def __init__(self):
            self._lines = [
                'data: {"choices": [{"delta": {"content": "Hi"}}]}',
                'data: {"choices": [{"delta": {"content": " there"}}]}',
                'data: [DONE]',
            ]

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        async def aiter_lines(self):
            for line in self._lines:
                yield line

    mock_client = MagicMock()
    mock_client.stream = MagicMock(return_value=MockStream())
    p._client = mock_client

    msgs = [LLMMessage(role="user", content="Hi")]
    chunks = []
    async for chunk in p.stream(msgs):
        chunks.append(chunk)
    assert "".join(chunks) == "Hi there"
