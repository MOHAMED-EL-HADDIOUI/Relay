from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials
from pydantic import BaseModel, Field

from app.security.rbac import get_current_user, require_role, security
from app.security.sso import (
    OIDCConfig,
    OIDCProvider,
    SAMLConfig,
    SSOManager,
    SSOProvider,
)

# Identity-provider callbacks are the only public entry points; every other
# SSO endpoint requires an authenticated principal.
_SSO_PUBLIC_PATH_ENDINGS = ("/callback", "/acs")


async def _require_sso_auth(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(security),
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
) -> None:
    if request.url.path.endswith(_SSO_PUBLIC_PATH_ENDINGS):
        return
    await get_current_user(credentials, x_api_key)


router = APIRouter(
    prefix="/api/v3/auth/sso",
    tags=["sso"],
    dependencies=[Depends(_require_sso_auth)],
)

_sso_manager: SSOManager | None = None


def init_sso(manager: SSOManager) -> None:
    global _sso_manager
    _sso_manager = manager


def get_sso_manager() -> SSOManager:
    if _sso_manager is None:
        raise HTTPException(status_code=503, detail="SSO not initialized")
    return _sso_manager


class OIDCLoginRequest(BaseModel):
    provider: str = Field(..., description="OIDC provider name (google, azure, okta, auth0, custom)")
    redirect_uri: str = Field(default="", description="Custom redirect URI")


class OIDCProviderConfigRequest(BaseModel):
    name: str
    provider: str = "custom"
    client_id: str
    client_secret: str
    issuer: str = ""
    authorization_endpoint: str = ""
    token_endpoint: str = ""
    userinfo_endpoint: str = ""
    jwks_uri: str = ""
    redirect_uri: str = "http://localhost:8000/api/v3/auth/sso/oidc/callback"
    scopes: list[str] = ["openid", "email", "profile"]
    role_mapping: dict[str, str] = {}
    default_role: str = "VIEWER"


class SAMLConfigRequest(BaseModel):
    name: str
    entity_id: str
    metadata_url: str = ""
    sso_url: str
    slo_url: str = ""
    certificate: str = ""
    attribute_mapping: dict[str, str] = {
        "email": "urn:oid:0.9.2342.19200300.100.1.3",
        "first_name": "urn:oid:2.5.4.42",
        "last_name": "urn:oid:2.5.4.4",
    }
    role_mapping: dict[str, str] = {}
    default_role: str = "VIEWER"


class SAMLCallbackRequest(BaseModel):
    saml_response: str
    relay_state: str


@router.get("/providers")
async def list_sso_providers() -> dict[str, Any]:
    manager = get_sso_manager()
    return {"providers": manager.list_providers()}


@router.post("/oidc/configure")
async def configure_oidc_provider(
    config: OIDCProviderConfigRequest,
    user: dict = Depends(require_role("ADMIN")),
) -> dict[str, Any]:
    manager = get_sso_manager()
    oidc_config = OIDCConfig(
        provider=OIDCProvider(config.provider),
        client_id=config.client_id,
        client_secret=config.client_secret,
        issuer=config.issuer,
        authorization_endpoint=config.authorization_endpoint,
        token_endpoint=config.token_endpoint,
        userinfo_endpoint=config.userinfo_endpoint,
        jwks_uri=config.jwks_uri,
        redirect_uri=config.redirect_uri,
        scopes=config.scopes,
        role_mapping=config.role_mapping,
        default_role=config.default_role,
    )
    manager.register_oidc(config.name, oidc_config)
    return {
        "status": "configured",
        "name": config.name,
        "provider": config.provider,
        "authorization_endpoint": oidc_config.authorization_endpoint,
    }


@router.post("/oidc/login")
async def oidc_login(request: OIDCLoginRequest) -> dict[str, Any]:
    manager = get_sso_manager()
    oidc_mgr = manager.get_oidc_manager(request.provider)
    if not oidc_mgr:
        raise HTTPException(status_code=404, detail=f"OIDC provider '{request.provider}' not configured")

    if request.redirect_uri:
        oidc_mgr.config.redirect_uri = request.redirect_uri

    login_url = oidc_mgr.generate_login_url()
    return {"login_url": login_url, "provider": request.provider}


@router.post("/oidc/callback")
async def oidc_callback(code: str, state: str) -> dict[str, Any]:
    manager = get_sso_manager()
    for _name, oidc_mgr in manager._oidc_providers.items():
        # Identity is only accepted from a token exchanged at the provider and
        # whose id_token signature + claims verified against the JWKS.
        claims = await oidc_mgr.exchange_code(code, state)
        if claims:
            session = oidc_mgr.map_claims_to_session(claims)
            manager.create_session(session)
            return {
                "status": "authenticated",
                "session_id": session.session_id,
                "user": session.to_dict(),
            }

    raise HTTPException(status_code=401, detail="Invalid OIDC callback")


@router.post("/saml/configure")
async def configure_saml_provider(
    config: SAMLConfigRequest,
    user: dict = Depends(require_role("ADMIN")),
) -> dict[str, Any]:
    manager = get_sso_manager()
    saml_config = SAMLConfig(
        entity_id=config.entity_id,
        metadata_url=config.metadata_url,
        sso_url=config.sso_url,
        slo_url=config.slo_url,
        certificate=config.certificate,
        attribute_mapping=config.attribute_mapping,
        role_mapping=config.role_mapping,
        default_role=config.default_role,
    )
    manager.register_saml(config.name, saml_config)
    return {
        "status": "configured",
        "name": config.name,
        "sso_url": config.sso_url,
        "entity_id": config.entity_id,
    }


@router.get("/saml/{provider_name}/login")
async def saml_login(provider_name: str) -> dict[str, Any]:
    manager = get_sso_manager()
    saml_mgr = manager.get_saml_manager(provider_name)
    if not saml_mgr:
        raise HTTPException(status_code=404, detail=f"SAML provider '{provider_name}' not configured")

    authn_request = saml_mgr.generate_authn_request()
    return {
        "sso_url": authn_request["sso_url"],
        "encoded_request": authn_request["encoded_request"],
        "relay_state": authn_request["relay_state"],
        "request_id": authn_request["request_id"],
    }


@router.post("/saml/{provider_name}/acs")
async def saml_acs(provider_name: str, callback: SAMLCallbackRequest) -> dict[str, Any]:
    manager = get_sso_manager()
    saml_mgr = manager.get_saml_manager(provider_name)
    if not saml_mgr:
        raise HTTPException(status_code=404, detail=f"SAML provider '{provider_name}' not configured")

    session = saml_mgr.validate_response(callback.saml_response, callback.relay_state)
    if not session:
        raise HTTPException(status_code=401, detail="Invalid SAML response")

    manager.create_session(session)
    return {
        "status": "authenticated",
        "session_id": session.session_id,
        "user": session.to_dict(),
    }


@router.post("/logout")
async def sso_logout(
    session_id: str,
    user: dict = Depends(require_role("ADMIN")),
) -> dict[str, str]:
    manager = get_sso_manager()
    session = manager.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    if session.provider == SSOProvider.OIDC:
        for oidc_mgr in manager._oidc_providers.values():
            oidc_mgr.revoke_session(session_id)
    elif session.provider == SSOProvider.SAML:
        for saml_mgr in manager._saml_providers.values():
            saml_mgr.revoke_session(session_id)

    manager.revoke_session(session_id)
    return {"status": "logged_out"}


@router.get("/sessions")
async def list_sessions(
    org_id: str = "",
    user: dict = Depends(require_role("ADMIN")),
) -> dict[str, Any]:
    manager = get_sso_manager()
    sessions = manager.list_sessions(org_id=org_id)
    return {
        "sessions": [s.to_dict() for s in sessions],
        "total": len(sessions),
    }


@router.get("/sessions/{session_id}")
async def get_session(
    session_id: str,
    user: dict = Depends(require_role("ADMIN")),
) -> dict[str, Any]:
    manager = get_sso_manager()
    session = manager.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found or expired")
    return session.to_dict()
