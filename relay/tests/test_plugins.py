import pytest

from app.plugins.base import (
    AgentPlugin,
    EvaluatorPlugin,
    MemoryPlugin,
    PluginBase,
    PluginMeta,
    PluginState,
    PluginType,
    PolicyPlugin,
    ToolPlugin,
)
from app.plugins.hooks import HookPoint, HookRegistry
from app.plugins.lifecycle import PluginLifecycle
from app.plugins.manifest import PluginAuthor, PluginManifest
from app.plugins.marketplace import MarketplacePlugin, PluginMarketplace
from app.plugins.registry import PluginRecord, PluginRegistry
from app.plugins.security import PluginSecurity
from app.plugins.validation import PluginValidator

# === Base Plugin Tests ===


def test_plugin_type_enum():
    assert PluginType.AGENT.value == "agent"
    assert PluginType.TOOL.value == "tool"
    assert PluginType.MEMORY.value == "memory"
    assert PluginType.PROVIDER.value == "provider"
    assert PluginType.EVALUATOR.value == "evaluator"
    assert PluginType.POLICY.value == "policy"


def test_plugin_state_enum():
    assert PluginState.DISCOVERED.value == "discovered"
    assert PluginState.INSTALLED.value == "installed"
    assert PluginState.ENABLED.value == "enabled"
    assert PluginState.RUNNING.value == "running"
    assert PluginState.DISABLED.value == "disabled"
    assert PluginState.FAILED.value == "failed"
    assert PluginState.REMOVED.value == "removed"


class DummyPlugin(PluginBase):
    def meta(self) -> PluginMeta:
        return PluginMeta(name="test", version="1.0.0", plugin_type=PluginType.TOOL)


def test_plugin_base_properties():
    p = DummyPlugin()
    p.plugin_id = "test@1.0.0"
    assert p.plugin_id == "test@1.0.0"
    assert p.state == PluginState.DISCOVERED
    p.config = {"key": "val"}
    assert p.config == {"key": "val"}


def test_plugin_to_dict():
    p = DummyPlugin()
    p.plugin_id = "test@1.0.0"
    d = p.to_dict()
    assert d["plugin_id"] == "test@1.0.0"
    assert d["name"] == "test"
    assert d["type"] == "tool"


class DummyAgent(AgentPlugin):
    def meta(self):
        return PluginMeta(name="agent", version="1.0.0", plugin_type=PluginType.AGENT)

    async def execute(self, task, context=None):
        return {"status": "success"}

    async def handle_message(self, message):
        pass


class DummyTool(ToolPlugin):
    def meta(self):
        return PluginMeta(name="tool", version="1.0.0", plugin_type=PluginType.TOOL)

    @property
    def tool_name(self):
        return "dummy"

    @property
    def tool_description(self):
        return "A dummy tool"

    async def execute(self, **kwargs):
        return {"result": "ok"}


class DummyMemory(MemoryPlugin):
    def meta(self):
        return PluginMeta(name="mem", version="1.0.0", plugin_type=PluginType.MEMORY)

    async def store(self, content, **kwargs):
        return {"id": "1"}

    async def search(self, query, k=5, **kwargs):
        return []

    async def delete(self, entry_id):
        return True


class DummyEvaluator(EvaluatorPlugin):
    def meta(self):
        return PluginMeta(name="eval", version="1.0.0", plugin_type=PluginType.EVALUATOR)

    @property
    def evaluator_name(self):
        return "test_eval"

    async def evaluate(self, result, context):
        return {"score": 1.0}


class DummyPolicy(PolicyPlugin):
    def meta(self):
        return PluginMeta(name="pol", version="1.0.0", plugin_type=PluginType.POLICY)

    @property
    def policy_name(self):
        return "test_policy"

    async def validate(self, action, context):
        return True


@pytest.mark.asyncio
async def test_agent_plugin_execute():
    p = DummyAgent()
    result = await p.execute("test task")
    assert result["status"] == "success"


@pytest.mark.asyncio
async def test_tool_plugin_execute():
    p = DummyTool()
    assert p.tool_name == "dummy"
    result = await p.execute()
    assert result["result"] == "ok"


@pytest.mark.asyncio
async def test_memory_plugin():
    p = DummyMemory()
    await p.store("test")
    await p.search("test")
    assert await p.delete("1") is True


@pytest.mark.asyncio
async def test_evaluator_plugin():
    p = DummyEvaluator()
    assert p.evaluator_name == "test_eval"
    result = await p.evaluate(None, {})
    assert result["score"] == 1.0


@pytest.mark.asyncio
async def test_policy_plugin():
    p = DummyPolicy()
    assert p.policy_name == "test_policy"
    assert await p.validate("safe_action", {}) is True


@pytest.mark.asyncio
async def test_plugin_lifecycle_hooks():
    p = DummyPlugin()
    await p.on_install()
    await p.on_enable()
    await p.on_disable()
    await p.on_uninstall()


# === Manifest Tests ===


def test_manifest_defaults():
    m = PluginManifest()
    assert m.name == ""
    assert m.version == ""
    assert m.license == "MIT"
    assert m.min_relay_version == "3.0"


def test_manifest_from_dict():
    m = PluginManifest.from_dict(
        {
            "name": "test-plugin",
            "version": "1.0.0",
            "type": "tool",
            "author": {"name": "Test", "company": "Corp"},
            "description": "A test plugin",
            "permissions": ["api.internal"],
            "tags": ["test"],
        }
    )
    assert m.name == "test-plugin"
    assert m.version == "1.0.0"
    assert m.plugin_type == PluginType.TOOL
    assert m.author.name == "Test"
    assert m.permissions == ["api.internal"]


def test_manifest_validate_valid():
    m = PluginManifest(name="test-plugin", version="1.0.0", plugin_type=PluginType.TOOL)
    errors = m.validate()
    assert len(errors) == 0


def test_manifest_validate_missing_name():
    m = PluginManifest(version="1.0.0")
    errors = m.validate()
    assert any("name" in e for e in errors)


def test_manifest_validate_bad_version():
    m = PluginManifest(name="test", version="1.0")
    errors = m.validate()
    assert any("semver" in e for e in errors)


def test_manifest_validate_bad_name():
    m = PluginManifest(name="test plugin!", version="1.0.0")
    errors = m.validate()
    assert any("alphanumeric" in e for e in errors)


def test_manifest_to_dict():
    m = PluginManifest(name="test", version="1.0.0", plugin_type=PluginType.AGENT)
    d = m.to_dict()
    assert d["name"] == "test"
    assert d["type"] == "agent"


def test_manifest_author():
    a = PluginAuthor(name="Test", email="t@t.com", company="Corp")
    assert a.name == "Test"
    assert a.email == "t@t.com"


# === Registry Tests ===


def test_registry_register():
    r = PluginRegistry()
    p = DummyPlugin()
    p.plugin_id = "test@1.0.0"
    record = PluginRecord(
        plugin_id="test@1.0.0", name="test", version="1.0.0", plugin_type=PluginType.TOOL, state=PluginState.INSTALLED
    )
    r.register(p, record)
    assert r.get("test@1.0.0") is not None
    assert r.get_instance("test@1.0.0") is p


def test_registry_unregister():
    r = PluginRegistry()
    record = PluginRecord(
        plugin_id="t@1", name="t", version="1.0.0", plugin_type=PluginType.TOOL, state=PluginState.INSTALLED
    )
    r.register(DummyPlugin(), record)
    assert r.unregister("t@1") is True
    assert r.get("t@1") is None


def test_registry_list_all():
    r = PluginRegistry()
    r.register(
        DummyPlugin(),
        PluginRecord(
            plugin_id="a@1", name="a", version="1.0.0", plugin_type=PluginType.TOOL, state=PluginState.INSTALLED
        ),
    )
    r.register(
        DummyAgent(),
        PluginRecord(
            plugin_id="b@1", name="b", version="1.0.0", plugin_type=PluginType.AGENT, state=PluginState.ENABLED
        ),
    )
    assert len(r.list_all()) == 2
    assert len(r.list_all(plugin_type=PluginType.TOOL)) == 1
    assert len(r.list_all(state=PluginState.ENABLED)) == 1


def test_registry_update_state():
    r = PluginRegistry()
    r.register(
        DummyPlugin(),
        PluginRecord(
            plugin_id="t@1", name="t", version="1.0.0", plugin_type=PluginType.TOOL, state=PluginState.INSTALLED
        ),
    )
    assert r.update_state("t@1", PluginState.ENABLED) is True
    assert r.get("t@1").state == PluginState.ENABLED


def test_registry_set_error():
    r = PluginRegistry()
    r.register(
        DummyPlugin(),
        PluginRecord(
            plugin_id="t@1", name="t", version="1.0.0", plugin_type=PluginType.TOOL, state=PluginState.INSTALLED
        ),
    )
    r.set_error("t@1", "something broke")
    assert r.get("t@1").state == PluginState.FAILED
    assert r.get("t@1").error == "something broke"


def test_registry_search():
    r = PluginRegistry()
    r.register(
        DummyPlugin(),
        PluginRecord(
            plugin_id="weather@1",
            name="weather",
            version="1.0.0",
            plugin_type=PluginType.TOOL,
            state=PluginState.INSTALLED,
        ),
    )
    results = r.search("weather")
    assert len(results) == 1


def test_registry_events():
    r = PluginRegistry()
    r.register(
        DummyPlugin(),
        PluginRecord(
            plugin_id="t@1", name="t", version="1.0.0", plugin_type=PluginType.TOOL, state=PluginState.INSTALLED
        ),
    )
    events = r.get_events("t@1")
    assert len(events) == 1
    assert events[0]["event"] == "registered"


def test_registry_count():
    r = PluginRegistry()
    r.register(
        DummyPlugin(),
        PluginRecord(
            plugin_id="a@1", name="a", version="1.0.0", plugin_type=PluginType.TOOL, state=PluginState.INSTALLED
        ),
    )
    assert r.count() == 1
    assert r.count(PluginType.TOOL) == 1
    assert r.count(PluginType.AGENT) == 0


# === Validation Tests ===


def test_validator_valid_manifest():
    v = PluginValidator()
    m = PluginManifest(name="test", version="1.0.0", plugin_type=PluginType.TOOL)
    errors = v.validate_manifest(m)
    assert len(errors) == 0


def test_validator_unknown_permission():
    v = PluginValidator()
    m = PluginManifest(name="test", version="1.0.0", permissions=["unknown.perm"])
    errors = v.validate_manifest(m)
    assert any("Unknown permission" in e for e in errors)


def test_validator_valid_permission():
    v = PluginValidator()
    m = PluginManifest(name="test", version="1.0.0", permissions=["api.internal", "database.read"])
    errors = v.validate_manifest(m)
    assert len(errors) == 0


def test_validator_version_compatibility():
    v = PluginValidator()
    assert v.validate_version_compatibility("1.0.0", "3.0", "3.1") is True
    assert v.validate_version_compatibility("1.0.0", "4.0", "3.1") is False


def test_validator_permissions_check():
    v = PluginValidator()
    ok, denied = v.validate_permissions(["api.internal", "admin.full"], ["api.internal"])
    assert ok is False
    assert "admin.full" in denied


def test_validator_config():
    v = PluginValidator()
    schema = {"required": ["token"], "optional": {"timeout": "int"}}
    errors = v.validate_config(schema, {})
    assert any("token" in e for e in errors)
    errors = v.validate_config(schema, {"token": "x", "timeout": "wrong"})
    assert any("timeout" in e for e in errors)


# === Security Tests ===


def test_security_grant_check():
    s = PluginSecurity()
    s.grant_permission("p1", "api.internal")
    assert s.check_permission("p1", "api.internal") is True
    assert s.check_permission("p1", "admin.full") is False


def test_security_revoke():
    s = PluginSecurity()
    s.grant_permission("p1", "api.internal")
    s.revoke_permission("p1", "api.internal")
    assert s.check_permission("p1", "api.internal") is False


def test_security_admin_full():
    s = PluginSecurity()
    s.grant_permission("p1", "admin.full")
    assert s.check_permission("p1", "any.permission") is True


def test_security_check_multiple():
    s = PluginSecurity()
    s.grant_permission("p1", "api.internal")
    s.grant_permission("p1", "database.read")
    ok, denied = s.check_permissions("p1", ["api.internal", "database.read", "admin.full"])
    assert ok is False
    assert "admin.full" in denied


def test_security_get_granted():
    s = PluginSecurity()
    s.grant_permission("p1", "api.internal")
    s.grant_permission("p1", "database.read")
    perms = s.get_granted("p1")
    assert "api.internal" in perms
    assert "database.read" in perms


def test_security_audit_log():
    s = PluginSecurity()
    s.grant_permission("p1", "api.internal")
    log = s.get_audit_log("p1")
    assert len(log) == 1
    assert log[0]["action"] == "permission_granted"


# === Lifecycle Tests ===


@pytest.mark.asyncio
async def test_lifecycle_install_from_class():
    reg = PluginRegistry()
    sec = PluginSecurity()
    lc = PluginLifecycle(reg, sec)
    m = PluginManifest(name="test-lc", version="1.0.0", plugin_type=PluginType.TOOL)
    plugin_id = await lc.install_from_class(m, DummyPlugin)
    assert reg.get(plugin_id) is not None
    assert reg.get(plugin_id).state == PluginState.INSTALLED


@pytest.mark.asyncio
async def test_lifecycle_enable_disable():
    reg = PluginRegistry()
    sec = PluginSecurity()
    lc = PluginLifecycle(reg, sec)
    m = PluginManifest(name="test-ed", version="1.0.0", plugin_type=PluginType.TOOL)
    pid = await lc.install_from_class(m, DummyPlugin)
    assert await lc.enable(pid) is True
    assert reg.get(pid).state == PluginState.ENABLED
    assert await lc.disable(pid) is True
    assert reg.get(pid).state == PluginState.DISABLED


@pytest.mark.asyncio
async def test_lifecycle_uninstall():
    reg = PluginRegistry()
    sec = PluginSecurity()
    lc = PluginLifecycle(reg, sec)
    m = PluginManifest(name="test-rm", version="1.0.0", plugin_type=PluginType.TOOL)
    pid = await lc.install_from_class(m, DummyPlugin)
    assert await lc.uninstall(pid) is True
    assert reg.get(pid) is None


@pytest.mark.asyncio
async def test_lifecycle_duplicate_install():
    reg = PluginRegistry()
    sec = PluginSecurity()
    lc = PluginLifecycle(reg, sec)
    m = PluginManifest(name="dup", version="1.0.0", plugin_type=PluginType.TOOL)
    await lc.install_from_class(m, DummyPlugin)
    with pytest.raises(ValueError, match="already installed"):
        await lc.install_from_class(m, DummyPlugin)


@pytest.mark.asyncio
async def test_lifecycle_enable_nonexistent():
    reg = PluginRegistry()
    sec = PluginSecurity()
    lc = PluginLifecycle(reg, sec)
    assert await lc.enable("nonexistent") is False


@pytest.mark.asyncio
async def test_lifecycle_get_status():
    reg = PluginRegistry()
    sec = PluginSecurity()
    lc = PluginLifecycle(reg, sec)
    m = PluginManifest(name="stat", version="1.0.0", plugin_type=PluginType.TOOL)
    pid = await lc.install_from_class(m, DummyPlugin)
    status = lc.get_status(pid)
    assert status is not None
    assert status["plugin_id"] == pid


@pytest.mark.asyncio
async def test_lifecycle_history():
    reg = PluginRegistry()
    sec = PluginSecurity()
    lc = PluginLifecycle(reg, sec)
    m = PluginManifest(name="hist", version="1.0.0", plugin_type=PluginType.TOOL)
    pid = await lc.install_from_class(m, DummyPlugin)
    await lc.enable(pid)
    history = lc.get_history(pid)
    assert len(history) >= 2


# === Hook Tests ===


@pytest.mark.asyncio
async def test_hook_register_and_execute():
    hr = HookRegistry()

    async def handler(ctx):
        return "hooked"

    hr.register("plugin-1", HookPoint.BEFORE_TASK, handler)
    results = await hr.execute(HookPoint.BEFORE_TASK, {})
    assert len(results) == 1
    assert results[0]["result"] == "hooked"


@pytest.mark.asyncio
async def test_hook_unregister():
    hr = HookRegistry()

    async def handler(ctx):
        return "ok"

    hook_id = hr.register("p1", HookPoint.AFTER_TASK, handler)
    assert hr.unregister(hook_id) is True
    results = await hr.execute(HookPoint.AFTER_TASK, {})
    assert len(results) == 0


@pytest.mark.asyncio
async def test_hook_unregister_all():
    hr = HookRegistry()

    async def h(ctx):
        return "ok"

    hr.register("p1", HookPoint.BEFORE_TASK, h)
    hr.register("p1", HookPoint.AFTER_TASK, h)
    hr.unregister_all("p1")
    results = await hr.execute(HookPoint.BEFORE_TASK, {})
    assert len(results) == 0


@pytest.mark.asyncio
async def test_hook_priority():
    hr = HookRegistry()
    order = []

    async def h1(ctx):
        order.append("first")

    async def h2(ctx):
        order.append("second")

    hr.register("p1", HookPoint.BEFORE_TASK, h1, priority=10)
    hr.register("p2", HookPoint.BEFORE_TASK, h2, priority=1)
    await hr.execute(HookPoint.BEFORE_TASK, {})
    assert order == ["second", "first"]


@pytest.mark.asyncio
async def test_hook_enable_disable():
    hr = HookRegistry()

    async def h(ctx):
        return "ok"

    hook_id = hr.register("p1", HookPoint.BEFORE_TASK, h)
    hr.disable_hook(hook_id)
    results = await hr.execute(HookPoint.BEFORE_TASK, {})
    assert len(results) == 0
    hr.enable_hook(hook_id)
    results = await hr.execute(HookPoint.BEFORE_TASK, {})
    assert len(results) == 1


@pytest.mark.asyncio
async def test_hook_error_handling():
    hr = HookRegistry()

    async def bad(ctx):
        raise RuntimeError("fail")

    hr.register("p1", HookPoint.BEFORE_TASK, bad)
    results = await hr.execute(HookPoint.BEFORE_TASK, {})
    assert "error" in results[0]


def test_hook_list():
    hr = HookRegistry()

    async def h(ctx):
        pass

    hr.register("p1", HookPoint.BEFORE_TASK, h)
    hooks = hr.list_hooks(HookPoint.BEFORE_TASK)
    assert len(hooks) == 1
    all_hooks = hr.list_hooks()
    assert len(all_hooks) == 1


# === Marketplace Tests ===


def test_marketplace_search():
    m = PluginMarketplace()
    results = m.search(query="weather")
    assert len(results) >= 1


def test_marketplace_search_type():
    m = PluginMarketplace()
    results = m.search(plugin_type="tool")
    assert len(results) >= 1


def test_marketplace_get():
    m = PluginMarketplace()
    p = m.get("github-tool")
    assert p is not None
    assert p.version == "1.0.0"


def test_marketplace_list_all():
    m = PluginMarketplace()
    assert len(m.list_all()) >= 5


def test_marketplace_download():
    m = PluginMarketplace()
    assert m.record_download("github-tool") is True
    p = m.get("github-tool")
    assert p.downloads == 301


def test_marketplace_review():
    m = PluginMarketplace()
    assert m.add_review("github-tool", 5.0, "Great plugin!") is True
    p = m.get("github-tool")
    assert p.ratings_count == 46


def test_marketplace_publish():
    m = PluginMarketplace()
    p = MarketplacePlugin(name="new-plugin", version="1.0.0", plugin_type="tool", author="Test", description="New")
    m.publish(p)
    assert m.get("new-plugin") is not None


def test_marketplace_remove():
    m = PluginMarketplace()
    m.publish(MarketplacePlugin(name="to-remove", version="1.0.0", plugin_type="tool", author="Test", description="R"))
    assert m.remove("to-remove") is True
    assert m.get("to-remove") is None


def test_marketplace_top_rated():
    m = PluginMarketplace()
    top = m.get_top_rated(3)
    assert len(top) <= 3


def test_marketplace_most_downloaded():
    m = PluginMarketplace()
    top = m.get_most_downloaded(3)
    assert len(top) <= 3


def test_marketplace_search_tags():
    m = PluginMarketplace()
    results = m.search(tags=["github"])
    assert len(results) >= 1
