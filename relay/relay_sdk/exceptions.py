"""Custom exceptions for the Relay SDK."""

from __future__ import annotations

from typing import Any

import httpx


class RelayError(Exception):
    """Base exception for all Relay SDK errors."""

    def __init__(self, message: str = "", status_code: int | None = None, response_body: str | None = None):
        super().__init__(message)
        self.status_code = status_code
        self.response_body = response_body


class AuthenticationError(RelayError):
    """Raised when authentication fails (401)."""


class NotFoundError(RelayError):
    """Raised when a resource is not found (404)."""


class RateLimitError(RelayError):
    """Raised when the API rate limit is exceeded (429)."""

    def __init__(self, message: str = "", retry_after: float | None = None, **kwargs):
        super().__init__(message, **kwargs)
        self.retry_after = retry_after


class ValidationError(RelayError):
    """Raised when request validation fails (422)."""


class APIError(RelayError):
    """Raised for general API errors."""


def map_status_to_exception(response: httpx.Response) -> None:
    """Raise a typed exception if the HTTP response indicates an error."""
    if response.is_success:
        return
    status = response.status_code
    try:
        body = response.json()
        message = body.get("message") or body.get("error") or response.text
    except Exception:
        message = response.text or f"HTTP {status}"

    if status == 401:
        raise AuthenticationError(str(message), status_code=status, response_body=response.text)
    elif status == 404:
        raise NotFoundError(str(message), status_code=status, response_body=response.text)
    elif status == 422:
        raise ValidationError(str(message), status_code=status, response_body=response.text)
    elif status == 429:
        retry_after = None
        header = response.headers.get("retry-after")
        if header:
            try:
                retry_after = float(header)
            except ValueError:
                pass
        raise RateLimitError(str(message), retry_after=retry_after, status_code=status, response_body=response.text)
    else:
        raise APIError(str(message), status_code=status, response_body=response.text)
