from app.plugins.base import EvaluatorPlugin, PluginMeta, PluginType


class CustomEvaluator(EvaluatorPlugin):
    def meta(self) -> PluginMeta:
        return PluginMeta(
            name="custom-evaluator",
            version="1.0.0",
            plugin_type=PluginType.EVALUATOR,
            author="Relay Team",
            description="Example custom evaluator",
        )

    @property
    def evaluator_name(self) -> str:
        return "custom_accuracy"

    async def evaluate(self, result, context: dict) -> dict:
        return {"custom_score": 0.95}
