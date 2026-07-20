from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Any

import structlog

from app.config import get_settings
from app.llm.base import LLMMessage, LLMProvider, LLMResponse, LLMUsageRecord
from app.llm.providers import ClaudeProvider, OpenAIProvider

logger = structlog.get_logger("relay.llm")
settings = get_settings()


class LLMManager:
    """Unified LLM interface with provider fallback, token tracking, and cost tracking."""

    def __init__(self) -> None:
        self._providers: dict[str, LLMProvider] = {}
        self._usage_log: list[LLMUsageRecord] = []
        self._total_cost: float = 0.0
        self._total_tokens: int = 0
        self._register_providers()

    def _register_providers(self) -> None:
        if settings.CLAUDE_API_KEY:
            self._providers["claude"] = ClaudeProvider()
        if settings.OPENAI_API_KEY:
            self._providers["openai"] = OpenAIProvider()

    def get_provider(self, name: str | None = None) -> LLMProvider:
        if name and name in self._providers:
            return self._providers[name]

        primary = settings.LLM_PROVIDER
        if primary in self._providers:
            return self._providers[primary]

        if self._providers:
            return next(iter(self._providers.values()))

        raise RuntimeError("No LLM providers configured. Set CLAUDE_API_KEY or OPENAI_API_KEY.")

    def get_fallback_chain(self) -> list[LLMProvider]:
        primary = settings.LLM_PROVIDER
        chain = []
        if primary in self._providers:
            chain.append(self._providers[primary])
        for name, provider in self._providers.items():
            if name != primary:
                chain.append(provider)
        return chain

    async def generate(
        self,
        messages: list[LLMMessage],
        model: str | None = None,
        provider: str | None = None,
        **kwargs: Any,
    ) -> LLMResponse:
        chain = self.get_fallback_chain()
        if provider and provider in self._providers:
            chain = [self._providers[provider]] + [p for p in chain if p.name != provider]

        last_error = None
        for llm in chain:
            try:
                response = await llm.generate(messages, model=model, **kwargs)
                self._record_usage(llm, response)
                return response
            except Exception as e:
                last_error = e
                logger.warning("llm_fallback", provider=llm.name, error=str(e))
                continue

        raise RuntimeError(f"All LLM providers failed. Last error: {last_error}")

    async def stream(
        self,
        messages: list[LLMMessage],
        model: str | None = None,
        provider: str | None = None,
        **kwargs: Any,
    ) -> AsyncIterator[str]:
        llm = self.get_provider(provider)
        async for chunk in llm.stream(messages, model=model, **kwargs):
            yield chunk

    async def tool_call(
        self,
        messages: list[LLMMessage],
        tools: list[dict[str, Any]],
        model: str | None = None,
        provider: str | None = None,
        **kwargs: Any,
    ) -> LLMResponse:
        chain = self.get_fallback_chain()
        if provider and provider in self._providers:
            chain = [self._providers[provider]] + [p for p in chain if p.name != provider]

        last_error = None
        for llm in chain:
            try:
                response = await llm.tool_call(messages, tools, model=model, **kwargs)
                self._record_usage(llm, response)
                return response
            except Exception as e:
                last_error = e
                logger.warning("llm_tool_call_fallback", provider=llm.name, error=str(e))
                continue

        raise RuntimeError(f"All LLM providers failed. Last error: {last_error}")

    def _record_usage(self, provider: LLMProvider, response: LLMResponse) -> None:
        cost = provider.estimate_cost(response.input_tokens, response.output_tokens, response.model)
        record = LLMUsageRecord(
            provider=response.provider,
            model=response.model,
            input_tokens=response.input_tokens,
            output_tokens=response.output_tokens,
            total_tokens=response.total_tokens,
            cost_usd=cost,
            duration_ms=response.duration_ms,
        )
        self._usage_log.append(record)
        self._total_cost += cost
        self._total_tokens += response.total_tokens

        logger.info(
            "llm_usage",
            provider=response.provider,
            model=response.model,
            tokens=response.total_tokens,
            cost_usd=round(cost, 6),
            duration_ms=response.duration_ms,
        )

    def get_usage_stats(self) -> dict[str, Any]:
        return {
            "total_tokens": self._total_tokens,
            "total_cost_usd": round(self._total_cost, 6),
            "calls": len(self._usage_log),
            "by_provider": self._usage_by_provider(),
        }

    def _usage_by_provider(self) -> dict[str, dict[str, Any]]:
        by_provider: dict[str, dict[str, Any]] = {}
        for record in self._usage_log:
            if record.provider not in by_provider:
                by_provider[record.provider] = {
                    "tokens": 0, "cost_usd": 0.0, "calls": 0
                }
            by_provider[record.provider]["tokens"] += record.total_tokens
            by_provider[record.provider]["cost_usd"] += record.cost_usd
            by_provider[record.provider]["calls"] += 1
        return by_provider

    async def close(self) -> None:
        for provider in self._providers.values():
            if hasattr(provider, "close"):
                await provider.close()
