from __future__ import annotations

import base64
import re
import secrets
import time
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from enum import StrEnum
from typing import Any
from urllib.parse import urlencode

import httpx
from jose import jwk
from jose import jwt as jose_jwt
from lxml import etree
from signxml import XMLVerifier


class SSOProvider(StrEnum):
    OIDC = "oidc"
    SAML = "saml"
    OAUTH2 = "oauth2"


class OIDCProvider(StrEnum):
    GOOGLE = "google"
    AZURE = "azure"
    OKTA = "okta"
    AUTH0 = "auth0"
    CUSTOM = "custom"


@dataclass
class OIDCConfig:
    provider: OIDCProvider = OIDCProvider.GOOGLE
    client_id: str = ""
    client_secret: str = ""
    issuer: str = ""
    authorization_endpoint: str = ""
    token_endpoint: str = ""
    userinfo_endpoint: str = ""
    jwks_uri: str = ""
    redirect_uri: str = "http://localhost:8000/api/v3/auth/sso/oidc/callback"
    scopes: list[str] = field(default_factory=lambda: ["openid", "email", "profile"])
    role_mapping: dict[str, str] = field(default_factory=dict)
    default_role: str = "VIEWER"

    @classmethod
    def google(cls, client_id: str, client_secret: str, redirect_uri: str = "") -> OIDCConfig:
        return cls(
            provider=OIDCProvider.GOOGLE,
            client_id=client_id,
            client_secret=client_secret,
            issuer="https://accounts.google.com",
            authorization_endpoint="https://accounts.google.com/o/oauth2/v2/auth",
            token_endpoint="https://oauth2.googleapis.com/token",
            userinfo_endpoint="https://openidconnect.googleapis.com/v1/userinfo",
            jwks_uri="https://www.googleapis.com/oauth2/v3/certs",
            redirect_uri=redirect_uri or "http://localhost:8000/api/v3/auth/sso/oidc/callback",
            scopes=["openid", "email", "profile"],
        )

    @classmethod
    def azure(cls, tenant_id: str, client_id: str, client_secret: str, redirect_uri: str = "") -> OIDCConfig:
        base = f"https://login.microsoftonline.com/{tenant_id}"
        return cls(
            provider=OIDCProvider.AZURE,
            client_id=client_id,
            client_secret=client_secret,
            issuer=f"https://login.microsoftonline.com/{tenant_id}/v2.0",
            authorization_endpoint=f"{base}/oauth2/v2.0/authorize",
            token_endpoint=f"{base}/oauth2/v2.0/token",
            userinfo_endpoint="https://graph.microsoft.com/oidc/userinfo",
            jwks_uri=f"{base}/discovery/v2.0/keys",
            redirect_uri=redirect_uri or "http://localhost:8000/api/v3/auth/sso/oidc/callback",
            scopes=["openid", "email", "profile"],
        )

    @classmethod
    def okta(cls, domain: str, client_id: str, client_secret: str, redirect_uri: str = "") -> OIDCConfig:
        return cls(
            provider=OIDCProvider.OKTA,
            client_id=client_id,
            client_secret=client_secret,
            issuer=f"https://{domain}/oauth2/default",
            authorization_endpoint=f"https://{domain}/oauth2/default/v1/authorize",
            token_endpoint=f"https://{domain}/oauth2/default/v1/token",
            userinfo_endpoint=f"https://{domain}/oauth2/default/v1/userinfo",
            jwks_uri=f"https://{domain}/oauth2/default/v1/keys",
            redirect_uri=redirect_uri or "http://localhost:8000/api/v3/auth/sso/oidc/callback",
            scopes=["openid", "email", "profile"],
        )

    @classmethod
    def auth0(cls, domain: str, client_id: str, client_secret: str, redirect_uri: str = "") -> OIDCConfig:
        return cls(
            provider=OIDCProvider.AUTH0,
            client_id=client_id,
            client_secret=client_secret,
            issuer=f"https://{domain}/",
            authorization_endpoint=f"https://{domain}/authorize",
            token_endpoint=f"https://{domain}/oauth/token",
            userinfo_endpoint=f"https://{domain}/userinfo",
            jwks_uri=f"https://{domain}/.well-known/jwks.json",
            redirect_uri=redirect_uri or "http://localhost:8000/api/v3/auth/sso/oidc/callback",
            scopes=["openid", "email", "profile"],
        )


@dataclass
class SAMLConfig:
    entity_id: str = ""
    metadata_url: str = ""
    sso_url: str = ""
    slo_url: str = ""
    certificate: str = ""
    signature_algorithm: str = "http://www.w3.org/2001/04/xmldsig-more#rsa-sha256"
    digest_algorithm: str = "http://www.w3.org/2001/04/xmlenc#sha256"
    attribute_mapping: dict[str, str] = field(
        default_factory=lambda: {
            "email": "urn:oid:0.9.2342.19200300.100.1.3",
            "first_name": "urn:oid:2.5.4.42",
            "last_name": "urn:oid:2.5.4.4",
            "groups": "urn:oid:1.3.6.1.4.1.5923.1.5.1.1",
        }
    )
    role_mapping: dict[str, str] = field(default_factory=dict)
    default_role: str = "VIEWER"


@dataclass
class SSOSession:
    session_id: str
    user_id: str
    email: str
    display_name: str
    provider: SSOProvider
    roles: list[str]
    org_id: str = ""
    workspace_id: str = ""
    created_at: datetime = field(default_factory=datetime.utcnow)
    expires_at: datetime = field(default_factory=lambda: datetime.utcnow() + timedelta(hours=8))
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def is_expired(self) -> bool:
        return datetime.utcnow() > self.expires_at

    def to_dict(self) -> dict[str, Any]:
        return {
            "session_id": self.session_id,
            "user_id": self.user_id,
            "email": self.email,
            "display_name": self.display_name,
            "provider": self.provider.value,
            "roles": self.roles,
            "org_id": self.org_id,
            "workspace_id": self.workspace_id,
            "created_at": self.created_at.isoformat(),
            "expires_at": self.expires_at.isoformat(),
            "metadata": self.metadata,
        }


class OIDCManager:
    """OIDC authorization-code flow with real token exchange.

    The callback identity is derived only from a cryptographically verified
    id_token (signature via the provider's JWKS, plus iss/aud/exp/nonce checks).
    No identity is fabricated from the ``state`` parameter.
    """

    def __init__(self, config: OIDCConfig) -> None:
        self._config = config
        self._sessions: dict[str, SSOSession] = {}
        self._state_store: dict[str, dict[str, Any]] = {}
        self._http_timeout = httpx.Timeout(10.0)

    @property
    def config(self) -> OIDCConfig:
        return self._config

    def generate_login_url(self, state: str | None = None) -> str:
        nonce = secrets.token_urlsafe(32)
        state = state or secrets.token_urlsafe(32)
        self._state_store[state] = {"ts": time.time(), "nonce": nonce}

        params = {
            "response_type": "code",
            "client_id": self._config.client_id,
            "redirect_uri": self._config.redirect_uri,
            "scope": " ".join(self._config.scopes),
            "state": state,
            "nonce": nonce,
        }
        return f"{self._config.authorization_endpoint}?{urlencode(params)}"

    def validate_callback(self, code: str, state: str) -> dict[str, Any] | None:
        record = self._state_store.get(state)
        if record is None:
            return None
        # States are single-use and expire after 10 minutes.
        if time.time() - record["ts"] > 600:
            self._state_store.pop(state, None)
            return None
        del self._state_store[state]
        return {
            "code": code,
            "state": state,
            "nonce": record["nonce"],
            "token_endpoint": self._config.token_endpoint,
            "jwks_uri": self._config.jwks_uri,
            "client_id": self._config.client_id,
            "client_secret": self._config.client_secret,
            "redirect_uri": self._config.redirect_uri,
        }

    async def exchange_code(self, code: str, state: str) -> dict[str, Any] | None:
        """Exchange the authorization code and return verified id_token claims.

        Performs the real token request against ``token_endpoint``, fetches the
        provider JWKS, and verifies the id_token signature plus iss/aud/exp/
        nonce before any identity is used. Returns None on any failure (the
        callback endpoint must then reject the request).
        """
        callback = self.validate_callback(code, state)
        if callback is None:
            return None

        try:
            async with httpx.AsyncClient(timeout=self._http_timeout) as client:
                token_resp = await client.post(
                    callback["token_endpoint"],
                    data={
                        "grant_type": "authorization_code",
                        "code": code,
                        "redirect_uri": callback["redirect_uri"],
                        "client_id": callback["client_id"],
                        "client_secret": callback["client_secret"],
                    },
                )
                if token_resp.status_code != 200:
                    return None
                token_data = token_resp.json()
                id_token = token_data.get("id_token")
                if not id_token:
                    return None

                jwks_resp = await client.get(callback["jwks_uri"])
                if jwks_resp.status_code != 200:
                    return None
                jwks = jwks_resp.json()
                header = jose_jwt.get_unverified_header(id_token)
                keys = [k for k in jwks.get("keys", []) if k.get("kid") == header.get("kid")]
                if not keys:
                    return None
                claims = jose_jwt.decode(
                    id_token,
                    jwk.construct(keys[0]),
                    algorithms=[
                        "RS256",
                        "RS384",
                        "RS512",
                        "ES256",
                        "ES384",
                        "ES512",
                        "PS256",
                        "PS384",
                        "PS512",
                    ],
                    audience=callback["client_id"],
                    issuer=self._config.issuer,
                )
                if claims.get("nonce") != callback["nonce"]:
                    return None
                return claims
        except Exception:
            return None

    def map_claims_to_session(self, claims: dict[str, Any]) -> SSOSession:
        email = claims.get("email", "")
        name = claims.get("name", claims.get("preferred_username", email))
        provider_roles = claims.get("roles", claims.get("groups", []))

        roles = [self._config.default_role]
        if isinstance(provider_roles, list):
            for provider_role in provider_roles:
                if provider_role in self._config.role_mapping:
                    roles.append(self._config.role_mapping[provider_role])

        session = SSOSession(
            session_id=secrets.token_urlsafe(32),
            user_id=claims.get("sub", ""),
            email=email,
            display_name=name,
            provider=SSOProvider.OIDC,
            roles=list(set(roles)),
            metadata={"oidc_claims": claims},
        )
        self._sessions[session.session_id] = session
        return session

    def get_session(self, session_id: str) -> SSOSession | None:
        session = self._sessions.get(session_id)
        if session and session.is_expired:
            del self._sessions[session_id]
            return None
        return session

    def revoke_session(self, session_id: str) -> bool:
        if session_id in self._sessions:
            del self._sessions[session_id]
            return True
        return False

    def generate_logout_url(self, session_id: str) -> str | None:
        session = self.get_session(session_id)
        if not session:
            return None
        self.revoke_session(session_id)
        return f"{self._config.issuer}/logout?client_id={self._config.client_id}"


class SAMLManager:
    def __init__(self, config: SAMLConfig) -> None:
        self._config = config
        self._sessions: dict[str, SSOSession] = {}
        self._request_ids: dict[str, float] = {}

    @property
    def config(self) -> SAMLConfig:
        return self._config

    def generate_authn_request(self) -> dict[str, str]:
        request_id = f"_relay_{secrets.token_urlsafe(16)}"
        self._request_ids[request_id] = time.time()

        issue_instant = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")

        xml = f"""<samlp:AuthnRequest
            xmlns:samlp="urn:oasis:names:tc:SAML:2.0:protocol"
            xmlns:saml="urn:oasis:names:tc:SAML:2.0:assertion"
            ID="{request_id}"
            Version="2.0"
            IssueInstant="{issue_instant}"
            Destination="{self._config.sso_url}"
            AssertionConsumerServiceURL="{self._config.entity_id}/acs"
            ProtocolBinding="urn:oasis:names:tc:SAML:2.0:bindings:HTTP-POST">
            <saml:Issuer>{self._config.entity_id}</saml:Issuer>
            <samlp:NameIDPolicy Format="urn:oasis:names:tc:SAML:1.1:nameid-format:emailAddress" AllowCreate="true"/>
        </samlp:AuthnRequest>"""

        encoded = base64.b64encode(xml.encode()).decode()
        return {
            "request_id": request_id,
            "sso_url": self._config.sso_url,
            "encoded_request": encoded,
            "relay_state": secrets.token_urlsafe(16),
        }

    def validate_response(self, saml_response: str, relay_state: str) -> SSOSession | None:
        """Validate a SAML response: base64 decode, verify XML signature against
        the configured IdP certificate, then enforce audience, recipient and
        time conditions. Fails closed on any check that does not pass.
        """
        try:
            decoded = base64.b64decode(saml_response, validate=True).decode()
            verified = self._verify_signature(decoded)
            if verified is None:
                return None
            if not self._validate_conditions(verified):
                return None
            return self._parse_assertion(verified)
        except Exception:
            return None

    @staticmethod
    def _to_pem(cert: str) -> str | None:
        cert = cert.strip()
        if not cert:
            return None
        if "-----BEGIN CERTIFICATE-----" in cert:
            return cert
        # Bare base64 DER certificate: wrap it into PEM form.
        body = re.sub(r"\s+", "", cert)
        if not body:
            return None
        lines = [body[i : i + 64] for i in range(0, len(body), 64)]
        return "-----BEGIN CERTIFICATE-----\n" + "\n".join(lines) + "\n-----END CERTIFICATE-----\n"

    def _verify_signature(self, xml: str) -> etree._Element | None:
        if not self._config.certificate:
            return None
        pem = self._to_pem(self._config.certificate)
        if pem is None:
            return None
        try:
            verified = XMLVerifier().verify(
                xml,
                x509_cert=pem,
                require_x509=True,
            )
            return verified.signed_xml
        except Exception:
            return None

    @staticmethod
    def _parse_time(value: str | None) -> datetime | None:
        if not value:
            return None
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(UTC)
        except ValueError:
            return None

    def _validate_conditions(self, root: etree._Element) -> bool:
        ns = {
            "saml": "urn:oasis:names:tc:SAML:2.0:assertion",
            "samlp": "urn:oasis:names:tc:SAML:2.0:protocol",
        }

        # Assertion must be directed at us: Audience == our entity id.
        audiences = root.findall(".//saml:Audience", ns)
        if not audiences or not any(aud.text and aud.text.strip() == self._config.entity_id for aud in audiences):
            return False

        # SubjectConfirmation Recipient must be our ACS URL.
        confirmations = root.findall(".//saml:SubjectConfirmationData", ns)
        if not confirmations or not any(conf.get("Recipient") == self._config.sso_url for conf in confirmations):
            return False

        now = datetime.utcnow().replace(tzinfo=UTC)

        # Time conditions: NotBefore / NotOnOrAfter on Conditions.
        conditions = root.findall(".//saml:Conditions", ns)
        for cond in conditions:
            not_before = self._parse_time(cond.get("NotBefore"))
            if not_before and now < not_before:
                return False
            not_on_or_after = self._parse_time(cond.get("NotOnOrAfter"))
            if not_on_or_after and now >= not_on_or_after:
                return False

        # SubjectConfirmationData NotOnOrAfter (replay window).
        for conf in confirmations:
            deadline = self._parse_time(conf.get("NotOnOrAfter"))
            if deadline and now >= deadline:
                return False

        # The response must reference one of the AuthnRequests we issued
        # (replay protection). Missing InResponseTo is rejected.
        in_response_to = root.get("InResponseTo")
        if not in_response_to or in_response_to not in self._request_ids:
            return False
        self._request_ids.pop(in_response_to, None)
        return True

    def _parse_assertion(self, root: etree._Element) -> SSOSession | None:
        ns = {"saml": "urn:oasis:names:tc:SAML:2.0:assertion"}

        def attribute_value(oid: str) -> str:
            for attr in root.findall(".//saml:Attribute", ns):
                if attr.get("Name") == oid:
                    value = attr.find("saml:AttributeValue", ns)
                    if value is not None and value.text:
                        return value.text.strip()
            return ""

        email = attribute_value(self._config.attribute_mapping.get("email", ""))
        if not email:
            return None

        first_name = attribute_value(self._config.attribute_mapping.get("first_name", ""))
        last_name = attribute_value(self._config.attribute_mapping.get("last_name", ""))
        groups_oid = self._config.attribute_mapping.get("groups", "")
        groups: list[str] = []
        if groups_oid:
            for attr in root.findall(".//saml:Attribute", ns):
                if attr.get("Name") == groups_oid:
                    for value in attr.findall("saml:AttributeValue", ns):
                        if value.text:
                            groups.append(value.text.strip())

        name_id = root.find(".//saml:NameID", ns)
        name_id_text = name_id.text.strip() if name_id is not None and name_id.text else email

        roles = [self._config.default_role]
        for group in groups:
            if group in self._config.role_mapping:
                roles.append(self._config.role_mapping[group])

        session = SSOSession(
            session_id=secrets.token_urlsafe(32),
            user_id=name_id_text,
            email=email,
            display_name=f"{first_name} {last_name}".strip() or email,
            provider=SSOProvider.SAML,
            roles=list(set(roles)),
            metadata={"saml_groups": groups},
        )
        self._sessions[session.session_id] = session
        return session

    def get_session(self, session_id: str) -> SSOSession | None:
        session = self._sessions.get(session_id)
        if session and session.is_expired:
            del self._sessions[session_id]
            return None
        return session

    def revoke_session(self, session_id: str) -> bool:
        if session_id in self._sessions:
            del self._sessions[session_id]
            return True
        return False

    def cleanup_old_requests(self, max_age_seconds: int = 300) -> int:
        cutoff = time.time() - max_age_seconds
        old = [k for k, v in self._request_ids.items() if v < cutoff]
        for k in old:
            del self._request_ids[k]
        return len(old)


class SSOManager:
    def __init__(self) -> None:
        self._oidc_providers: dict[str, OIDCManager] = {}
        self._saml_providers: dict[str, SAMLManager] = {}
        self._all_sessions: dict[str, SSOSession] = {}

    def register_oidc(self, name: str, config: OIDCConfig) -> OIDCManager:
        manager = OIDCManager(config)
        self._oidc_providers[name] = manager
        return manager

    def register_saml(self, name: str, config: SAMLConfig) -> SAMLManager:
        manager = SAMLManager(config)
        self._saml_providers[name] = manager
        return manager

    def get_oidc_manager(self, name: str) -> OIDCManager | None:
        return self._oidc_providers.get(name)

    def get_saml_manager(self, name: str) -> SAMLManager | None:
        return self._saml_providers.get(name)

    def get_session(self, session_id: str) -> SSOSession | None:
        session = self._all_sessions.get(session_id)
        if session and session.is_expired:
            del self._all_sessions[session_id]
            return None
        return session

    def create_session(self, session: SSOSession) -> SSOSession:
        self._all_sessions[session.session_id] = session
        return session

    def revoke_session(self, session_id: str) -> bool:
        if session_id in self._all_sessions:
            del self._all_sessions[session_id]
            return True
        return False

    def list_sessions(self, org_id: str = "") -> list[SSOSession]:
        sessions = list(self._all_sessions.values())
        if org_id:
            sessions = [s for s in sessions if s.org_id == org_id]
        return [s for s in sessions if not s.is_expired]

    def list_providers(self) -> dict[str, list[str]]:
        return {
            "oidc": list(self._oidc_providers.keys()),
            "saml": list(self._saml_providers.keys()),
        }
