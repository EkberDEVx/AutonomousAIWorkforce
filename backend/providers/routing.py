from collections.abc import Iterable

from backend.providers.contracts import ModelCapability, ModelConfig


def select_models(
    models: Iterable[ModelConfig],
    required_capabilities: tuple[ModelCapability, ...],
) -> list[ModelConfig]:
    required = set(required_capabilities)
    return [model for model in models if required.issubset(set(model.capabilities))]
