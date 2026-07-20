from app.plugins.base import AgentPlugin, PluginMeta, PluginType


class WeatherAgent(AgentPlugin):
    def meta(self) -> PluginMeta:
        return PluginMeta(
            name="weather-agent",
            version="1.0.0",
            plugin_type=PluginType.AGENT,
            author="Relay Team",
            description="Weather information agent",
            permissions=["api.external", "network.access"],
        )

    async def execute(self, task: str, context: dict | None = None) -> dict:
        return {"status": "success", "weather": "sunny", "temp": 72}

    async def handle_message(self, message) -> None:
        pass
