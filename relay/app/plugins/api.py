from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.plugins.lifecycle import PluginLifecycle
from app.plugins.marketplace import PluginMarketplace
from app.plugins.registry import PluginRegistry
from app.plugins.security import PluginSecurity
from app.plugins.validation import PluginValidator
from app.security.rbac import get_current_user

router = APIRouter(prefix="/api/v4/plugins", tags=["plugins"], dependencies=[Depends(get_current_user)])

_registry = PluginRegistry()
_security = PluginSecurity()
_lifecycle = PluginLifecycle(_registry, _security)
_marketplace = PluginMarketplace()
_validator = PluginValidator()


class PluginInstallRequest(BaseModel):
    name: str
    version: str = "1.0.0"
    plugin_type: str = "tool"
    description: str = ""
    permissions: list[str] = []
    config: dict[str, Any] = {}


class PluginConfigUpdate(BaseModel):
    config: dict[str, Any] = {}


class ReviewRequest(BaseModel):
    rating: float
    review: str
    reviewer: str = "anonymous"


@router.get("")
async def list_plugins(plugin_type: str | None = None):
    from app.plugins.base import PluginType

    pt = PluginType(plugin_type) if plugin_type else None
    records = _registry.list_all(plugin_type=pt)
    return {"plugins": [r.__dict__ for r in records], "count": len(records)}


@router.post("/install")
async def install_plugin(req: PluginInstallRequest):
    from app.plugins.base import PluginBase, PluginType
    from app.plugins.manifest import PluginManifest

    manifest = PluginManifest(
        name=req.name,
        version=req.version,
        plugin_type=PluginType(req.plugin_type),
        description=req.description,
        permissions=req.permissions,
        config=req.config,
    )

    class StubPlugin(PluginBase):
        def meta(self):
            return manifest

    try:
        plugin_id = await _lifecycle.install_from_class(manifest, StubPlugin)
        return {"plugin_id": plugin_id, "status": "installed"}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/{plugin_id}/enable")
async def enable_plugin(plugin_id: str):
    ok = await _lifecycle.enable(plugin_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Plugin not found or cannot be enabled")
    return {"plugin_id": plugin_id, "status": "enabled"}


@router.post("/{plugin_id}/disable")
async def disable_plugin(plugin_id: str):
    ok = await _lifecycle.disable(plugin_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Plugin not found or cannot be disabled")
    return {"plugin_id": plugin_id, "status": "disabled"}


@router.delete("/{plugin_id}")
async def uninstall_plugin(plugin_id: str):
    ok = await _lifecycle.uninstall(plugin_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Plugin not found")
    return {"plugin_id": plugin_id, "status": "removed"}


@router.get("/{plugin_id}/logs")
async def get_plugin_logs(plugin_id: str):
    events = _registry.get_events(plugin_id)
    return {"plugin_id": plugin_id, "events": events}


@router.get("/{plugin_id}/permissions")
async def get_plugin_permissions(plugin_id: str):
    perms = _security.get_granted(plugin_id)
    return {"plugin_id": plugin_id, "permissions": perms}


@router.get("/marketplace/search")
async def marketplace_search(q: str = "", type: str = ""):
    results = _marketplace.search(query=q, plugin_type=type)
    return {"results": [p.__dict__ for p in results], "count": len(results)}


@router.get("/marketplace/top")
async def marketplace_top(limit: int = 10):
    top = _marketplace.get_top_rated(limit)
    return {"plugins": [p.__dict__ for p in top]}


@router.post("/marketplace/{name}/download")
async def marketplace_download(name: str):
    ok = _marketplace.record_download(name)
    if not ok:
        raise HTTPException(status_code=404, detail="Plugin not found in marketplace")
    return {"name": name, "status": "downloaded"}


@router.post("/marketplace/{name}/review")
async def marketplace_review(name: str, req: ReviewRequest):
    ok = _marketplace.add_review(name, req.rating, req.review, req.reviewer)
    if not ok:
        raise HTTPException(status_code=404, detail="Plugin not found")
    return {"name": name, "status": "reviewed"}
