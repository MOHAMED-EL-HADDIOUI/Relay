from app.plugins.base import PolicyPlugin, PluginMeta, PluginType


class SecurityPolicy(PolicyPlugin):
    def meta(self) -> PluginMeta:
        return PluginMeta(
            name="security-policy",
            version="1.0.0",
            plugin_type=PluginType.POLICY,
            author="Relay Team",
            description="Security governance policy",
        )

    @property
    def policy_name(self) -> str:
        return "security_check"

    async def validate(self, action: str, context: dict) -> bool:
        dangerous = ["drop", "delete", "truncate", "os.remove"]
        action_lower = action.lower()
        return not any(d in action_lower for d in dangerous)
