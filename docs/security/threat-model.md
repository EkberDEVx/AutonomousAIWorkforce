# Initial Threat Model

## Trust boundaries

- Renderer to Electron main process
- Preload API to backend API
- Backend to providers and external integrations
- Agents to tools and the host filesystem
- Workers to local and cloud data
- Retrieved content to model and tool instructions

## High-priority threats

- Credential disclosure to the renderer or logs
- Prompt injection from documents, browser content, tool output, or model responses
- Path traversal and unauthorized filesystem access
- SSRF through browser and integration tools
- Command injection and unapproved process execution
- Excessive spend, context use, retries, or execution time
- State corruption after crashes or cancellation
- Supply-chain compromise and unsigned updates

## Required controls

- Renderer sandbox, context isolation, and Node integration disabled
- Strict IPC schemas and backend authorization checks
- Capability-based permissions and filesystem/network allowlists
- Secret metadata only in relational storage; secrets in OS keychain or Key Vault
- Containerized workers with resource limits
- Explicit approval for high-risk operations
- Audit and structured execution traces
- Dependency and secret scanning in CI
