import pytest
from app.security.auth import AuthManager
from app.security.rbac import RBACMiddleware, Permission


def test_password_hash():
    am = AuthManager()
    h = am.hash_password("secret")
    assert am.verify_password("secret", h)
    assert not am.verify_password("wrong", h)


def test_token_create_decode():
    am = AuthManager()
    tokens = am.create_tokens("user1", "ADMIN")
    payload = am.decode_token(tokens.access_token)
    assert payload["sub"] == "user1"
    assert payload["role"] == "ADMIN"
    assert payload["type"] == "access"


def test_token_refresh():
    am = AuthManager()
    tokens = am.create_tokens("user1", "DEVELOPER")
    new_tokens = am.refresh_access_token(tokens.refresh_token)
    assert new_tokens is not None


def test_token_invalid():
    am = AuthManager()
    assert am.decode_token("garbage") is None


def test_api_key_generate_validate():
    am = AuthManager()
    raw, kid = am.generate_api_key("u1", "test-key")
    info = am.validate_api_key(raw)
    assert info is not None
    assert info.user_id == "u1"


def test_api_key_revoke():
    am = AuthManager()
    raw, kid = am.generate_api_key("u1", "test")
    key_hash = __import__("hashlib").sha256(raw.encode()).hexdigest()
    am.revoke_api_key(key_hash)
    assert am.validate_api_key(raw) is None


def test_rbac_admin_all():
    rbac = RBACMiddleware(AuthManager())
    for p in Permission:
        assert rbac.check_permission("ADMIN", p)


def test_rbac_viewer_limited():
    rbac = RBACMiddleware(AuthManager())
    assert rbac.check_permission("VIEWER", Permission.TASK_READ)
    assert not rbac.check_permission("VIEWER", Permission.TASK_CREATE)


def test_rbac_developer():
    rbac = RBACMiddleware(AuthManager())
    assert rbac.check_permission("DEVELOPER", Permission.TASK_CREATE)
    assert not rbac.check_permission("DEVELOPER", Permission.USER_MANAGE)


def test_rbac_agent():
    rbac = RBACMiddleware(AuthManager())
    assert rbac.check_permission("AGENT", Permission.TOOL_EXECUTE)
    assert not rbac.check_permission("AGENT", Permission.APPROVAL_MANAGE)


def test_password_different_hashes():
    am = AuthManager()
    h1 = am.hash_password("pass1")
    h2 = am.hash_password("pass2")
    assert h1 != h2


def test_token_different_users():
    am = AuthManager()
    t1 = am.create_tokens("alice", "ADMIN")
    t2 = am.create_tokens("bob", "VIEWER")
    p1 = am.decode_token(t1.access_token)
    p2 = am.decode_token(t2.access_token)
    assert p1["sub"] == "alice"
    assert p2["sub"] == "bob"


def test_api_key_different_keys():
    am = AuthManager()
    raw1, _ = am.generate_api_key("u1", "key1")
    raw2, _ = am.generate_api_key("u2", "key2")
    assert raw1 != raw2


def test_rbac_unknown_role():
    rbac = RBACMiddleware(AuthManager())
    assert not rbac.check_permission("UNKNOWN", Permission.TASK_READ)


def test_token_expired():
    am = AuthManager()
    tokens = am.create_tokens("user1", "ADMIN")
    payload = am.decode_token(tokens.access_token)
    assert "exp" in payload


def test_api_key_label():
    am = AuthManager()
    raw, kid = am.generate_api_key("u1", "production-key")
    info = am.validate_api_key(raw)
    assert info.label == "production-key"
