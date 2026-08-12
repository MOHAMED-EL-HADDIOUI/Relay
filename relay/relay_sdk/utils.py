"""Utility functions: retry decorator, pagination, streaming."""

from __future__ import annotations

import asyncio
import functools
import logging
from collections.abc import AsyncIterator, Callable
from typing import Any, TypeVar

from relay_sdk.exceptions import RateLimitError

logger = logging.getLogger("relay_sdk")

T = TypeVar("T")


# ── Retry decorator ────────────────────────────────────────────────────────


def retry(
    max_attempts: int = 3,
    base_delay: float = 1.0,
    backoff: float = 2.0,
    retryable_exceptions: tuple[type[Exception], ...] = (RateLimitError,),
) -> Callable:
    """Decorator that retries a function on transient errors with exponential backoff."""

    def decorator(func: Callable) -> Callable:
        if asyncio.iscoroutinefunction(func):

            @functools.wraps(func)
            async def async_wrapper(*args: Any, **kwargs: Any) -> Any:
                last_exc: Exception | None = None
                delay = base_delay
                for attempt in range(1, max_attempts + 1):
                    try:
                        return await func(*args, **kwargs)
                    except retryable_exceptions as exc:
                        last_exc = exc
                        if isinstance(exc, RateLimitError) and exc.retry_after:
                            delay = exc.retry_after
                        logger.warning(
                            "Retry %d/%d after %.1fs due to %s",
                            attempt,
                            max_attempts,
                            delay,
                            type(exc).__name__,
                        )
                        await asyncio.sleep(delay)
                        delay *= backoff
                raise last_exc  # type: ignore[misc]

            return async_wrapper  # type: ignore[return-value]
        else:

            @functools.wraps(func)
            def sync_wrapper(*args: Any, **kwargs: Any) -> Any:
                last_exc: Exception | None = None
                delay = base_delay
                for attempt in range(1, max_attempts + 1):
                    try:
                        return func(*args, **kwargs)
                    except retryable_exceptions as exc:
                        last_exc = exc
                        if isinstance(exc, RateLimitError) and exc.retry_after:
                            delay = exc.retry_after
                        logger.warning(
                            "Retry %d/%d after %.1fs due to %s",
                            attempt,
                            max_attempts,
                            delay,
                            type(exc).__name__,
                        )
                        import time

                        time.sleep(delay)
                        delay *= backoff
                raise last_exc  # type: ignore[misc]

            return sync_wrapper  # type: ignore[return-value]

    return decorator


# ── Pagination helper ──────────────────────────────────────────────────────


async def paginate_all(
    fetch_fn: Callable[[int, int], Any],
    page_size: int = 20,
    max_pages: int | None = None,
) -> list[Any]:
    """Fetch all pages from a paginated endpoint.

    Args:
        fetch_fn: async callable(page, page_size) -> PaginatedResponse
        page_size: items per page
        max_pages: optional cap on number of pages to fetch

    Returns:
        Flattened list of all items across pages.
    """
    from relay_sdk.models import PaginatedResponse

    all_items: list[Any] = []
    page = 1
    while True:
        result: PaginatedResponse = await fetch_fn(page, page_size)
        all_items.extend(result.items)
        if not result.has_more:
            break
        page += 1
        if max_pages and page > max_pages:
            break
    return all_items


# ── Streaming support ──────────────────────────────────────────────────────


async def stream_response(response: Any) -> AsyncIterator[bytes]:
    """Yield chunks from an httpx streaming response.

    Usage:
        async with client.stream("GET", "/endpoint") as resp:
            async for chunk in stream_response(resp):
                process(chunk)
    """
    async for chunk in response.aiter_bytes():
        yield chunk


async def stream_sse(response: Any) -> AsyncIterator[dict[str, str]]:
    """Yield parsed Server-Sent Events from a streaming response.

    Each dict has keys: event, data, id, retry (where present).
    """
    current_event: str | None = None
    current_data: list[str] = []
    current_id: str | None = None

    async for line in response.aiter_lines():
        line = line.rstrip("\r\n")

        if not line:
            # End of event block
            if current_data is not None:
                yield {
                    "event": current_event or "message",
                    "data": "\n".join(current_data),
                    "id": current_id or "",
                }
            current_event = None
            current_data = []
            current_id = None
            continue

        if line.startswith(":"):
            continue  # comment line

        if ":" in line:
            field, value = line.split(":", 1)
            value = value.lstrip(" ")
        else:
            field = line
            value = ""

        if field == "event":
            current_event = value
        elif field == "data":
            current_data.append(value)
        elif field == "id":
            current_id = value
