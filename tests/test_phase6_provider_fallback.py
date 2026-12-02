from backend.autonomy.provider_intelligence import ProviderIntelligence


def test_model_routing_exposes_fallback_or_limitation() -> None:
    intelligence = ProviderIntelligence()
    selected = intelligence.select_model(("text", "tool_calling"))
    assert selected is not None
    fallbacks = intelligence.fallback_models(("text", "tool_calling"))
    assert isinstance(fallbacks, list)


def test_missing_capability_has_no_compatible_model() -> None:
    selected = ProviderIntelligence().select_model(("audio_output",))
    assert selected is None
