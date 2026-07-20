from __future__ import annotations

import hashlib
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

import bcrypt
import jwt

from app.config import get_settings

settings = get_settings()


@dataclass
class TokenPair:
    access_token: str
    refresh_token: str
    expires_in: int
    token_type: str = "bearer"


@dataclass
class APIKeyInfo:
    key_id: str
    user_id: str
    name: str
    permissions: list[str]
    is_active: bool

    @property
    def label(self) -> str:
        return self.name


class AuthManager:
    """JWT authentication and API key management."""

    def __init__(self, secret_key: str | None = None) -> None:
        self._secret_key = secret_key or settings.SECRET_KEY
        self._algorithm = "HS256"
        self._access_ttl = timedelta(minutes=30)
        self._refresh_ttl = timedelta(days=7)
        self._api_keys: dict[str, dict[str, Any]] = {}

    def hash_password(self, password: str) -> str:
        password_bytes = password.encode("utf-8")[:72]
        salt = bcrypt.gensalt()
        return bcrypt.hashpw(password_bytes, salt).decode("utf-8")

    def verify_password(self, plain: str, hashed: str) -> bool:
        try:
            return bcrypt.checkpw(
                plain.encode("utf-8")[:72],
                hashed.encode("utf-8"),
            )
        except Exception:
            return False

    def create_tokens(self, user_id: str, role: str, extra_claims: dict | None = None) -> TokenPair:
        now = datetime.utcnow()
        access_payload = {
            "sub": user_id,
            "role": role,
            "type": "access",
            "iat": now,
            "exp": now + self._access_ttl,
            "jti": secrets.token_hex(16),
        }
        if extra_claims:
            access_payload.update(extra_claims)

        refresh_payload = {
            "sub": user_id,
            "type": "refresh",
            "iat": now,
            "exp": now + self._refresh_ttl,
            "jti": secrets.token_hex(16),
        }

        return TokenPair(
            access_token=jwt.encode(access_payload, self._secret_key, algorithm=self._algorithm),
            refresh_token=jwt.encode(refresh_payload, self._secret_key, algorithm=self._algorithm),
            expires_in=int(self._access_ttl.total_seconds()),
        )

    def decode_token(self, token: str) -> dict[str, Any] | None:
        try:
            return jwt.decode(token, self._secret_key, algorithms=[self._algorithm])
        except jwt.ExpiredSignatureError:
            return None
        except jwt.InvalidTokenError:
            return None

    def refresh_access_token(self, refresh_token: str) -> TokenPair | None:
        payload = self.decode_token(refresh_token)
        if payload is None or payload.get("type") != "refresh":
            return None
        return self.create_tokens(payload["sub"], payload.get("role", "VIEWER"))

    def generate_api_key(self, user_id: str, name: str, permissions: list[str] | None = None,
                         expires_in_days: int | None = None) -> tuple[str, str]:
        raw_key = f"relay_{secrets.token_urlsafe(32)}"
        key_hash = hashlib.sha256(raw_key.encode()).hexdigest()
        key_id = secrets.token_hex(8)

        expires_at = None
        if expires_in_days:
            expires_at = datetime.utcnow() + timedelta(days=expires_in_days)

        self._api_keys[key_hash] = {
            "key_id": key_id,
            "user_id": user_id,
            "name": name,
            "permissions": permissions or [],
            "is_active": True,
            "expires_at": expires_at,
            "created_at": datetime.utcnow(),
        }

        return raw_key, key_id

    def validate_api_key(self, raw_key: str) -> APIKeyInfo | None:
        key_hash = hashlib.sha256(raw_key.encode()).hexdigest()
        key_data = self._api_keys.get(key_hash)

        if key_data is None:
            return None
        if not key_data["is_active"]:
            return None
        if key_data.get("expires_at") and key_data["expires_at"] < datetime.utcnow():
            return None

        return APIKeyInfo(
            key_id=key_data["key_id"],
            user_id=key_data["user_id"],
            name=key_data["name"],
            permissions=key_data["permissions"],
            is_active=key_data["is_active"],
        )

    def revoke_api_key(self, key_hash: str) -> bool:
        if key_hash in self._api_keys:
            self._api_keys[key_hash]["is_active"] = False
            return True
        return False


def extract_bearer_token(authorization: str | None) -> str | None:
    if authorization and authorization.startswith("Bearer "):
        return authorization[7:]
    return None


def extract_api_key(x_api_key: str | None) -> str | None:
    return x_api_key if x_api_key else None
