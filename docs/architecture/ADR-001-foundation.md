# ADR-001: Local-first modular monorepo foundation

## Status

Accepted for Phase 0.

## Context

The platform requires independent desktop, backend, orchestration, provider, execution, and persistence concerns. The initial deployment is a Windows 10/11 desktop application used by one user, while later deployments may scale to Azure.

## Decision

- Use a monorepo with independently runnable backend and renderer processes.
- Use FastAPI, Pydantic, SQLAlchemy, and Alembic for the Python backend.
- Use Electron, React, TypeScript, Vite, and Tailwind for the desktop application.
- Use LangGraph for hierarchical orchestration after provider and agent contracts exist.
- Use LiteLLM behind an application-owned provider gateway rather than coupling orchestration directly to providers.
- Use SQLite for local state and PostgreSQL for deployed multi-user/cloud state.
- Keep Azure integrations optional until local behavior is stable.
- Use capability-based permissions, allowlists, containers, and explicit approval for high-risk operations.

## Consequences

Phase 0 establishes contracts and runnable shells but does not add provider credentials or autonomous behavior. Additional frameworks will be adopted only when a concrete module requires them.
