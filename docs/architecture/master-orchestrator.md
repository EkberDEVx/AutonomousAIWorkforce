# Master Orchestrator

## Execution model

The orchestrator owns task lifecycle and maintains a dependency graph of typed subtasks. It uses the existing agent registry for capability assignment and the provider registry/routing module for model suggestions. LangGraph is not required for the initial execution graph because the graph is deterministic, persisted, and small enough to implement with explicit dependency resolution.

Independent ready subtasks execute concurrently with `asyncio.gather`. Subtasks with dependencies begin only after every dependency succeeds. Agent output is structured and verified before completion. Failed subtasks retain error and retry history; dependency failures propagate.

## Persistence

SQLite stores task plans and execution events locally. Task state is reloaded from SQLite, so completed work and partial results survive process restarts. Pause/cancel control is process-local until resume/cancel state is persisted as part of task status.

## Verification

The deterministic test executor provides independent, credential-free orchestration verification. It does not claim to validate real provider or agent quality. Real provider execution must add adapter-level health, credentials, schemas, and audit traces before marking production delivery complete.
