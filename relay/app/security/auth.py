from __future__ import annotations

import base64
import hashlib
import json
import os
import secrets
import tempfile
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

import bcrypt
import jwt
from cryptography.fernet import Fernet, InvalidToken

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
    """JWT authentication and API key management.

    Refresh tokens are single-use: every successful refresh revokes the
    presented token (jti denylist) and issues a fresh pair. The denylist is
    capped and pruned so it cannot grow without bound.
    """

    MAX_REVOKED_TOKENS = 10_000

    # The API-key store is shared across instances: API keys are created through
    # one manager (e.g. the auth routes) but validated through fresh manager
    # instances inside dependency resolution, so a per-instance dict would make
    # every generated key unverifiable.
    _api_keys: dict[str, dict[str, Any]] = {}
    _store_loaded_paths: set[str] = set()

    def __init__(
        self,
        secret_key: str | None = None,
        key_store_path: str | None = None,
    ) -> None:
        self._secret_key = secret_key or settings.SECRET_KEY
        self._algorithm = "HS256"
        self._access_ttl = timedelta(minutes=30)
        self._refresh_ttl = timedelta(days=7)
        self._revoked_jtis: dict[str, float] = {}
        self._key_store_path = key_store_path if key_store_path is not None else settings.API_KEY_STORE_PATH
        self._fernet = Fernet(base64.urlsafe_b64encode(hashlib.sha256(self._secret_key.encode()).digest()))
        self._load_key_store()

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
        jti = payload.get("jti")
        if not jti or jti in self._revoked_jtis:
            return None
        self._revoke_jti(jti, payload.get("exp"))
        return self.create_tokens(payload["sub"], payload.get("role", "VIEWER"))

    def revoke_refresh_token(self, refresh_token: str) -> bool:
        """Revoke a refresh token so it can no longer be used."""
        payload = self.decode_token(refresh_token)
        if payload is None or payload.get("type") != "refresh":
            return False
        jti = payload.get("jti")
        if not jti:
            return False
        self._revoke_jti(jti, payload.get("exp"))
        return True

    def _revoke_jti(self, jti: str, exp: Any) -> None:
        exp_ts = exp if isinstance(exp, (int, float)) else None
        self._revoked_jtis[jti] = float(exp_ts) if exp_ts else float(datetime.utcnow().timestamp())
        if len(self._revoked_jtis) > self.MAX_REVOKED_TOKENS:
            self._prune_revoked_jtis()

    def _prune_revoked_jtis(self) -> None:
        now_ts = datetime.utcnow().timestamp()
        stale = [jti for jti, exp in self._revoked_jtis.items() if exp <= now_ts]
        for jti in stale:
            self._revoked_jtis.pop(jti, None)
        if len(self._revoked_jtis) > self.MAX_REVOKED_TOKENS:
            for jti in list(self._revoked_jtis)[: self.MAX_REVOKED_TOKENS // 2]:
                self._revoked_jtis.pop(jti, None)

    def generate_api_key(
        self, user_id: str, name: str, permissions: list[str] | None = None, expires_in_days: int | None = None
    ) -> tuple[str, str]:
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
        self._persist_key_store()

        return raw_key, key_id

    def list_api_keys(self, user_id: str | None = None) -> list[dict[str, Any]]:
        keys = []
        for data in self._api_keys.values():
            if user_id and data["user_id"] != user_id:
                continue
            keys.append(
                {
                    "key_id": data["key_id"],
                    "name": data["name"],
                    "user_id": data["user_id"],
                    "is_active": data["is_active"],
                    "permissions": data["permissions"],
                    "created_at": data["created_at"].isoformat() if data.get("created_at") else None,
                    "expires_at": data["expires_at"].isoformat() if data.get("expires_at") else None,
                }
            )
        return keys

    def rotate_api_key(self, raw_key: str, new_name: str | None = None) -> tuple[str, str] | None:
        """Revoke the presented key and issue a replacement with the same grants."""
        key_hash = hashlib.sha256(raw_key.encode()).hexdigest()
        key_data = self._api_keys.get(key_hash)
        if key_data is None or not key_data["is_active"]:
            return None
        if key_data.get("expires_at") and key_data["expires_at"] < datetime.utcnow():
            return None
        key_data["is_active"] = False
        return self.generate_api_key(
            key_data["user_id"],
            new_name or key_data["name"],
            permissions=list(key_data["permissions"]),
        )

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
            self._persist_key_store()
            return True
        return False

    def revoke_api_key_by_id(self, key_id: str) -> bool:
        for data in self._api_keys.values():
            if data["key_id"] == key_id and data["is_active"]:
                data["is_active"] = False
                self._persist_key_store()
                return True
        return False

    def _load_key_store(self) -> None:
        path = self._key_store_path
        if not path:
            return
        if path in self._store_loaded_paths:
            return
        try:
            with open(path, encoding="utf-8") as f:
                token = f.read()
            payload = self._fernet.decrypt(token.encode("utf-8"))
            data = json.loads(payload.decode("utf-8"))
            if isinstance(data, dict):
                for key_hash, entry in data.items():
                    if "created_at" in entry and entry["created_at"]:
                        entry["created_at"] = datetime.fromisoformat(entry["created_at"])
                    if "expires_at" in entry and entry["expires_at"]:
                        entry["expires_at"] = datetime.fromisoformat(entry["expires_at"])
                    self._api_keys[key_hash] = entry
        except (OSError, InvalidToken, ValueError, json.JSONDecodeError):
            return
        finally:
            self._store_loaded_paths.add(path)

    def _persist_key_store(self) -> None:
        path = self._key_store_path
        if not path:
            return
        plain = {
            key_hash: {
                **entry,
                "created_at": entry["created_at"].isoformat() if entry.get("created_at") else None,
                "expires_at": entry["expires_at"].isoformat() if entry.get("expires_at") else None,
            }
            for key_hash, entry in self._api_keys.items()
        }
        token = self._fernet.encrypt(json.dumps(plain).encode("utf-8")).decode("utf-8")
        try:
            dirpath = os.path.dirname(os.path.abspath(path))
            os.makedirs(dirpath, exist_ok=True)
            fd, tmp = tempfile.mkstemp(dir=dirpath, prefix=".akstore-", suffix=".tmp")
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as fh:
                    fh.write(token)
                os.chmod(tmp, 0o600)
                os.replace(tmp, path)
            except BaseException:
                try:
                    os.unlink(tmp)
                except OSError:
                    pass
                raise
        except OSError:
            return


def extract_bearer_token(authorization: str | None) -> str | None:
    if authorization and authorization.startswith("Bearer "):
        return authorization[7:]
    return None


def extract_api_key(x_api_key: str | None) -> str | None:
    return x_api_key if x_api_key else None
