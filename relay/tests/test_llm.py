from app.llm.base import LLMMessage, LLMResponse


def test_llm_message():
    msg = LLMMessage(role="user", content="hello")
    assert msg.role == "user"
    assert msg.content == "hello"


def test_llm_message_system():
    msg = LLMMessage(role="system", content="You are helpful")
    assert msg.role == "system"


def test_llm_response():
    resp = LLMResponse(
        content="response text",
        model="test-model",
        provider="claude",
        input_tokens=10,
        output_tokens=20,
        total_tokens=30,
    )
    assert resp.content == "response text"
    assert resp.model == "test-model"
    assert resp.provider == "claude"
    assert resp.input_tokens == 10
    assert resp.output_tokens == 20


def test_llm_response_empty():
    resp = LLMResponse(content="", model="", provider="")
    assert resp.content == ""
