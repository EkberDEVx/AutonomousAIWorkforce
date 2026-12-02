# AI Provider Gateway

The application owns provider and model registries. Provider SDK details and cloud credentials are isolated from orchestration and never exposed to Electron renderer code.

Phase 2 provides provider/model metadata, capability declarations, provider status, and capability-based model selection. Real network calls are added only behind adapters that implement the shared completion contract. Provider credentials will be stored in OS secure storage or Azure Key Vault and referenced by metadata only.

Initial routing supports capability matching and deterministic fallback order. Cost, latency, reliability, and preference strategies will be configured once usage data and provider health observations exist.
