# Model Routing

Provider intelligence extends `backend/providers/registry.py` and `routing.py`. It maps agent-required capability names to declared model capabilities, prefers compatible configured models, exposes ordered fallbacks, and returns no model for unknown or unsupported capabilities.

No paid provider credentials or live provider calls are introduced. Usage/cost values are not fabricated. If provider usage data becomes available, it must be attached to execution traces by future provider adapters.
