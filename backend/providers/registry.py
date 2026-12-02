from backend.providers.contracts import ModelCapability, ModelConfig, ProviderConfig, ProviderStatus


PROVIDERS: dict[str, ProviderConfig] = {
    "openai": ProviderConfig(id="openai", name="OpenAI", requires_api_key=True),
    "anthropic": ProviderConfig(id="anthropic", name="Anthropic", requires_api_key=True),
    "google": ProviderConfig(id="google", name="Google Gemini", requires_api_key=True),
    "deepseek": ProviderConfig(id="deepseek", name="DeepSeek", requires_api_key=True),
    "qwen": ProviderConfig(id="qwen", name="Qwen", requires_api_key=True),
    "groq": ProviderConfig(id="groq", name="Groq", requires_api_key=True),
    "openrouter": ProviderConfig(id="openrouter", name="OpenRouter", requires_api_key=True),
    "huggingface": ProviderConfig(id="huggingface", name="Hugging Face", requires_api_key=True),
    "ollama": ProviderConfig(id="ollama", name="Ollama", base_url="http://127.0.0.1:11434", requires_api_key=False),
}


MODELS: dict[str, ModelConfig] = {
    "openai/gpt-4o-mini": ModelConfig(
        id="openai/gpt-4o-mini",
        provider_id="openai",
        display_name="GPT-4o mini",
        capabilities=(ModelCapability.TEXT, ModelCapability.VISION, ModelCapability.TOOL_CALLING, ModelCapability.STRUCTURED_OUTPUT),
        context_window=128_000,
    ),
    "ollama/qwen3": ModelConfig(
        id="ollama/qwen3",
        provider_id="ollama",
        display_name="Qwen 3 (Ollama)",
        capabilities=(ModelCapability.TEXT, ModelCapability.REASONING, ModelCapability.TOOL_CALLING),
        context_window=32_768,
    ),
}


def get_provider_status(provider_id: str, configured_provider_ids: set[str]) -> ProviderStatus:
    provider = PROVIDERS.get(provider_id)
    if provider is None:
        return ProviderStatus.NOT_CONFIGURED
    if not provider.requires_api_key:
        return ProviderStatus.AVAILABLE
    return ProviderStatus.AVAILABLE if provider_id in configured_provider_ids else ProviderStatus.NOT_CONFIGURED
