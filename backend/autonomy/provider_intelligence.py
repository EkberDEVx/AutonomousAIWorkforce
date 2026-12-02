from backend.providers.contracts import ModelCapability, ModelConfig
from backend.providers.registry import MODELS
from backend.providers.routing import select_models


class ProviderIntelligence:
    def select_model(self, required_capabilities: tuple[str, ...], preferred_model: str | None = None) -> ModelConfig | None:
        capability_map = {
            "text": ModelCapability.TEXT,
            "reasoning": ModelCapability.REASONING,
            "vision": ModelCapability.VISION,
            "tool_calling": ModelCapability.TOOL_CALLING,
            "structured_output": ModelCapability.STRUCTURED_OUTPUT,
            "long_context": ModelCapability.LONG_CONTEXT,
            "embeddings": ModelCapability.EMBEDDINGS,
        }
        unknown = tuple(capability for capability in required_capabilities if capability not in capability_map)
        if unknown:
            return None
        mapped = tuple(capability_map[capability] for capability in required_capabilities)
        if preferred_model:
            preferred = MODELS.get(preferred_model)
            if preferred and set(mapped).issubset(set(preferred.capabilities)):
                return preferred
        matches = select_models(MODELS.values(), mapped)
        return matches[0] if matches else None

    def fallback_models(self, required_capabilities: tuple[str, ...]) -> list[ModelConfig]:
        mapped = tuple(ModelCapability[capability.upper()] for capability in required_capabilities if capability.upper() in ModelCapability.__members__)
        return select_models(MODELS.values(), mapped)

    def _matching(self, required_capabilities: tuple[str, ...]) -> list[ModelConfig]:
        return [model for model in MODELS.values() if all(capability in {item.value for item in model.capabilities} for capability in required_capabilities)]
