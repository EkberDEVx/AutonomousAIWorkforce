from backend.providers.contracts import ModelCapability, ProviderStatus
from backend.providers.registry import MODELS, PROVIDERS, get_provider_status
from backend.providers.routing import select_models


def test_initial_provider_registry_contains_cloud_and_local_options() -> None:
    assert "openai" in PROVIDERS
    assert "ollama" in PROVIDERS


def test_unconfigured_cloud_provider_is_not_available() -> None:
    assert get_provider_status("openai", set()) == ProviderStatus.NOT_CONFIGURED


def test_local_provider_is_available_without_api_key() -> None:
    assert get_provider_status("ollama", set()) == ProviderStatus.AVAILABLE


def test_model_capability_routing() -> None:
    matches = select_models(MODELS.values(), (ModelCapability.TEXT, ModelCapability.TOOL_CALLING))
    assert "openai/gpt-4o-mini" in {model.id for model in matches}
