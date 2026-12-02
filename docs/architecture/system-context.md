# System Context

```mermaid
flowchart LR
	U[User] --> D[Electron Desktop]
	D -->|Validated IPC| P[Preload API]
	P --> B[FastAPI Backend]
	B --> O[Master Orchestrator]
	O --> A[Agent Registry and Runtime]
	A --> G[AI Provider Gateway]
	A --> T[Tool Registry]
	T --> F[Isolated Execution Workers]
	B --> DB[(SQLite / PostgreSQL)]
	B --> M[Object Storage / Artifacts]
```

The Electron renderer does not access Node.js, credentials, or the filesystem directly. The preload boundary exposes only typed, validated operations. The backend owns provider credentials, orchestration, persistence, permissions, and tool execution.
