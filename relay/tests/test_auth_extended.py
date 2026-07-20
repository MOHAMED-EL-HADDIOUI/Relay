import pytest
from app.security.auth import (
    AuthManager, TokenPair, APIKeyInfo,
    extract_bearer_token, extract_api_key,
)


def test_auth_manager_create_tokens():
    mgr = AuthManager(secret_key="test-secret-key-12345")
    tokens = mgr.create_tokens("user-1", "ADMIN")
    assert isinstance(tokens, TokenPair)
    assert len(tokens.access_token) > 0
    assert len(tokens.refresh_token) > 0
    assert tokens.expires_in > 0
    assert tokens.token_type == "bearer"


def test_auth_manager_decode_token():
    mgr = AuthManager(secret_key="test-secret-key-12345")
    tokens = mgr.create_tokens("user-2", "DEVELOPER")
    payload = mgr.decode_token(tokens.access_token)
    assert payload is not None
    assert payload["sub"] == "user-2"
    assert payload["role"] == "DEVELOPER"
    assert payload["type"] == "access"


def test_auth_manager_decode_refresh():
    mgr = AuthManager(secret_key="test-secret-key-12345")
    tokens = mgr.create_tokens("user-3", "VIEWER")
    payload = mgr.decode_token(tokens.refresh_token)
    assert payload is not None
    assert payload["type"] == "refresh"


def test_auth_manager_decode_invalid():
    mgr = AuthManager(secret_key="test-secret-key-12345")
    payload = mgr.decode_token("invalid-token")
    assert payload is None


def test_auth_manager_decode_wrong_key():
    mgr1 = AuthManager(secret_key="key1")
    mgr2 = AuthManager(secret_key="key2")
    tokens = mgr1.create_tokens("user", "ADMIN")
    payload = mgr2.decode_token(tokens.access_token)
    assert payload is None


def test_auth_manager_refresh():
    mgr = AuthManager(secret_key="test-secret-key-12345")
    tokens = mgr.create_tokens("user-4", "ADMIN")
    new_tokens = mgr.refresh_access_token(tokens.refresh_token)
    assert new_tokens is not None
    assert new_tokens.access_token != tokens.access_token


def test_auth_manager_refresh_with_access():
    mgr = AuthManager(secret_key="test-secret-key-12345")
    tokens = mgr.create_tokens("user-5", "ADMIN")
    result = mgr.refresh_access_token(tokens.access_token)
    assert result is None


def test_auth_manager_refresh_invalid():
    mgr = AuthManager(secret_key="test-secret-key-12345")
    result = mgr.refresh_access_token("invalid")
    assert result is None


def test_auth_manager_api_key():
    mgr = AuthManager(secret_key="test-secret-key-12345")
    raw_key, key_id = mgr.generate_api_key("user-6", "test-key", permissions=["task.create"])
    assert raw_key.startswith("relay_")
    assert len(key_id) > 0

    info = mgr.validate_api_key(raw_key)
    assert info is not None
    assert info.key_id == key_id
    assert info.user_id == "user-6"
    assert info.name == "test-key"
    assert info.label == "test-key"
    assert "task.create" in info.permissions
    assert info.is_active is True


def test_auth_manager_api_key_invalid():
    mgr = AuthManager(secret_key="test-secret-key-12345")
    info = mgr.validate_api_key("relay_invalid_key")
    assert info is None


def test_auth_manager_api_key_revoke():
    mgr = AuthManager(secret_key="test-secret-key-12345")
    raw_key, key_id = mgr.generate_api_key("user-7", "revoke-me")
    info = mgr.validate_api_key(raw_key)
    assert info is not None

    key_hash = __import__("hashlib").sha256(raw_key.encode()).hexdigest()
    mgr.revoke_api_key(key_hash)
    info2 = mgr.validate_api_key(raw_key)
    assert info2 is None


def test_auth_manager_api_key_revoke_nonexistent():
    mgr = AuthManager(secret_key="test-secret-key-12345")
    result = mgr.revoke_api_key("nonexistent-hash")
    assert result is False


def test_auth_manager_api_key_expires():
    mgr = AuthManager(secret_key="test-secret-key-12345")
    raw_key, _ = mgr.generate_api_key("user-8", "expiring", expires_in_days=-1)
    info = mgr.validate_api_key(raw_key)
    assert info is None


def test_auth_manager_extra_claims():
    mgr = AuthManager(secret_key="test-secret-key-12345")
    tokens = mgr.create_tokens("user-9", "ADMIN", extra_claims={"org": "acme"})
    payload = mgr.decode_token(tokens.access_token)
    assert payload["org"] == "acme"


def test_auth_manager_hash_password():
    mgr = AuthManager(secret_key="test-secret-key-12345")
    hashed = mgr.hash_password("mypassword")
    assert hashed != "mypassword"
    assert mgr.verify_password("mypassword", hashed) is True
    assert mgr.verify_password("wrongpassword", hashed) is False


def test_extract_bearer_token():
    assert extract_bearer_token("Bearer abc123") == "abc123"
    assert extract_bearer_token("Basic abc123") is None
    assert extract_bearer_token(None) is None
    assert extract_bearer_token("") is None


def test_extract_api_key():
    assert extract_api_key("relay_key_123") == "relay_key_123"
    assert extract_api_key(None) is None
    assert extract_api_key("") is None
