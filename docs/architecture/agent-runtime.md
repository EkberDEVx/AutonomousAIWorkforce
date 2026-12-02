# Agent Runtime

Agents are declared by capability rather than implemented as framework-specific classes. The runtime contract accepts an objective and structured context and returns a typed result. Framework adapters may change internally without changing orchestration contracts.

The deterministic runtime exists for CI and orchestration verification without paid provider access. It is not a substitute for LLM-backed agents. LLM-backed execution will require explicit provider selection, tool permissions, output schemas, budgets, and audit traces.
