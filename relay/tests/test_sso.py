from app.security.sso import (
    OIDCConfig,
    OIDCManager,
    OIDCProvider,
    SAMLConfig,
    SAMLManager,
    SSOManager,
    SSOProvider,
    SSOSession,
)


class TestOIDCConfig:
    def test_default_config(self):
        config = OIDCConfig()
        assert config.provider == OIDCProvider.GOOGLE
        assert config.client_id == ""
        assert "openid" in config.scopes

    def test_google_config(self):
        config = OIDCConfig.google("client123", "secret456")
        assert config.provider == OIDCProvider.GOOGLE
        assert config.client_id == "client123"
        assert "accounts.google.com" in config.issuer

    def test_azure_config(self):
        config = OIDCConfig.azure("tenant1", "client1", "secret1")
        assert config.provider == OIDCProvider.AZURE
        assert "tenant1" in config.issuer

    def test_okta_config(self):
        config = OIDCConfig.okta("dev-1234.okta.com", "client1", "secret1")
        assert config.provider == OIDCProvider.OKTA
        assert "okta.com" in config.issuer

    def test_auth0_config(self):
        config = OIDCConfig.auth0("dev.auth0.com", "client1", "secret1")
        assert config.provider == OIDCProvider.AUTH0
        assert "auth0.com" in config.issuer


class TestOIDCManager:
    def setup_method(self):
        self.config = OIDCConfig.google("client123", "secret456")
        self.manager = OIDCManager(self.config)

    def test_generate_login_url(self):
        url = self.manager.generate_login_url()
        assert "accounts.google.com" in url
        assert "client_id=client123" in url
        assert "response_type=code" in url

    def test_validate_callback(self):
        url = self.manager.generate_login_url()
        import re

        state_match = re.search(r"state=([^&]+)", url)
        state = state_match.group(1) if state_match else "state_abc"
        result = self.manager.validate_callback("auth_code_123", state)
        assert result is not None
        assert result["code"] == "auth_code_123"

    def test_validate_callback_invalid_state(self):
        result = self.manager.validate_callback("auth_code_123", "invalid_state")
        assert result is None

    def test_map_claims_to_session(self):
        self.config.role_mapping = {"admin": "ADMIN"}
        self.manager = OIDCManager(self.config)
        claims = {
            "sub": "user123",
            "email": "user@example.com",
            "name": "Test User",
            "roles": ["admin"],
        }
        session = self.manager.map_claims_to_session(claims)
        assert session.email == "user@example.com"
        assert session.provider == SSOProvider.OIDC
        assert "ADMIN" in session.roles

    def test_get_session(self):
        claims = {"sub": "user123", "email": "user@example.com", "name": "Test User"}
        session = self.manager.map_claims_to_session(claims)
        retrieved = self.manager.get_session(session.session_id)
        assert retrieved is not None
        assert retrieved.email == "user@example.com"

    def test_revoke_session(self):
        claims = {"sub": "user123", "email": "user@example.com", "name": "Test User"}
        session = self.manager.map_claims_to_session(claims)
        assert self.manager.revoke_session(session.session_id) is True
        assert self.manager.get_session(session.session_id) is None

    def test_generate_logout_url(self):
        claims = {"sub": "user123", "email": "user@example.com", "name": "Test User"}
        session = self.manager.map_claims_to_session(claims)
        url = self.manager.generate_logout_url(session.session_id)
        assert url is not None
        assert "accounts.google.com" in url


class TestSAMLConfig:
    def test_default_config(self):
        config = SAMLConfig()
        assert config.entity_id == ""
        assert config.sso_url == ""
        assert "email" in config.attribute_mapping

    def test_custom_config(self):
        config = SAMLConfig(
            entity_id="relay-entity",
            sso_url="https://idp.example.com/sso",
            certificate="CERT_DATA",
        )
        assert config.entity_id == "relay-entity"
        assert config.sso_url == "https://idp.example.com/sso"


class TestSAMLManager:
    def setup_method(self):
        self.config = SAMLConfig(
            entity_id="relay-entity",
            sso_url="https://idp.example.com/sso",
        )
        self.manager = SAMLManager(self.config)

    def test_generate_authn_request(self):
        result = self.manager.generate_authn_request()
        assert "request_id" in result
        assert result["sso_url"] == "https://idp.example.com/sso"
        assert "encoded_request" in result
        assert "relay_state" in result

    def test_validate_response_invalid(self):
        session = self.manager.validate_response("invalid_saml", "relay123")
        assert session is None

    def test_cleanup_old_requests(self):
        self.manager.generate_authn_request()
        self.manager.generate_authn_request()
        import time

        time.sleep(0.1)
        cleaned = self.manager.cleanup_old_requests(max_age_seconds=0)
        assert cleaned == 2


class TestSSOSession:
    def test_session_creation(self):
        session = SSOSession(
            session_id="sess123",
            user_id="user123",
            email="user@example.com",
            display_name="Test User",
            provider=SSOProvider.OIDC,
            roles=["admin", "viewer"],
        )
        assert session.session_id == "sess123"
        assert session.email == "user@example.com"
        assert not session.is_expired

    def test_session_to_dict(self):
        session = SSOSession(
            session_id="sess123",
            user_id="user123",
            email="user@example.com",
            display_name="Test User",
            provider=SSOProvider.OIDC,
            roles=["admin"],
        )
        d = session.to_dict()
        assert d["session_id"] == "sess123"
        assert d["email"] == "user@example.com"
        assert "admin" in d["roles"]


class TestSSOManager:
    def setup_method(self):
        self.manager = SSOManager()

    def test_register_oidc(self):
        config = OIDCConfig.google("client1", "secret1")
        mgr = self.manager.register_oidc("google", config)
        assert isinstance(mgr, OIDCManager)

    def test_register_saml(self):
        config = SAMLConfig(entity_id="e1", sso_url="https://idp/sso")
        mgr = self.manager.register_saml("okta", config)
        assert isinstance(mgr, SAMLManager)

    def test_get_oidc_manager(self):
        config = OIDCConfig.google("client1", "secret1")
        self.manager.register_oidc("google", config)
        assert self.manager.get_oidc_manager("google") is not None
        assert self.manager.get_oidc_manager("nonexistent") is None

    def test_get_saml_manager(self):
        config = SAMLConfig(entity_id="e1", sso_url="https://idp/sso")
        self.manager.register_saml("okta", config)
        assert self.manager.get_saml_manager("okta") is not None

    def test_create_and_get_session(self):
        session = SSOSession(
            session_id="sess1",
            user_id="user1",
            email="user@test.com",
            display_name="User",
            provider=SSOProvider.OIDC,
            roles=[],
        )
        self.manager.create_session(session)
        assert self.manager.get_session("sess1") is not None

    def test_revoke_session(self):
        session = SSOSession(
            session_id="sess1",
            user_id="user1",
            email="user@test.com",
            display_name="User",
            provider=SSOProvider.OIDC,
            roles=[],
        )
        self.manager.create_session(session)
        assert self.manager.revoke_session("sess1") is True
        assert self.manager.get_session("sess1") is None

    def test_list_sessions(self):
        for i in range(3):
            session = SSOSession(
                session_id=f"sess{i}",
                user_id=f"user{i}",
                email=f"user{i}@test.com",
                display_name=f"User {i}",
                provider=SSOProvider.OIDC,
                roles=[],
            )
            self.manager.create_session(session)
        sessions = self.manager.list_sessions()
        assert len(sessions) == 3

    def test_list_providers(self):
        config = OIDCConfig.google("client1", "secret1")
        self.manager.register_oidc("google", config)
        providers = self.manager.list_providers()
        assert "google" in providers["oidc"]
