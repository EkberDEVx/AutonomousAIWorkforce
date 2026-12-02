# Phase 6 Implementation Plan

## Baseline

Baseline verification: 26 Python tests passed, 2 Electron desktop tests passed, and the renderer production build passed before Phase 6 changes.

## Reusable components

- `backend/orchestration/contracts.py`: Phase 4 typed task and subtask schemas.
- `backend/orchestration/engine.py`: dependency-aware concurrent execution, retries, cancellation, pause/resume, and result propagation.
- `backend/database/repository.py`: persisted tasks and execution events.
- `backend/tools/registry.py`: central tool discovery and declarations.
- `backend/tools/pipeline.py`: permission, validation, redaction, idempotency, timeout, and audit boundaries.
- `backend/tools/service.py`: concrete filesystem, Git, terminal, browser policy, and document executors.
- `backend/providers/registry.py` and `routing.py`: provider/model metadata and capability matching.
- `backend/api/main.py`: FastAPI route composition and loopback/CORS boundary.
- `backend/orchestration/streaming.py`: existing SSE event transport.
- React task workspace and Electron preload boundary.

## Missing capabilities

- Complete capability-rich agent registry definitions.
- Persistent structured inter-agent messages.
- Autonomous Master Agent state machine and lifecycle checkpoints.
- Dynamic executable planning fields and replanning.
- Independent verification and result classification.
- Project/task/agent memory with provenance.
- Approval persistence and approval-gated operations.
- Provider fallback/usage metadata adapter.
- Autonomous Workspace UI and approval center.
- Deterministic mock-provider end-to-end Fibonacci workflow.

## Architectural conflicts

- The Phase 4 static planner is deterministic and not a true autonomous Master Agent. It will be extended, not replaced.
- The existing subtask schema lacks title, parent task, expected output, required tools, execution strategy, verification criteria, and retry policy. Additive fields will preserve old plans.
- Agent execution currently uses a deterministic runtime and is not provider-backed. Agent adapters will execute real Phase 5 tools or explicitly report unsupported provider work.
- LangGraph is not required for the first implementation: the Phase 4 explicit dependency loop is simpler and already persisted.
- Phase 5 tool executors are not asynchronous-provider agents. Agents will call the existing pipeline; they will not receive host access directly.

## New modules

- `backend/agents/autonomous.py`
- `backend/agents/messages.py`
- `backend/autonomy/contracts.py`
- `backend/autonomy/master_agent.py`
- `backend/autonomy/planner.py`
- `backend/autonomy/verification.py`
- `backend/autonomy/memory.py`
- `backend/autonomy/approvals.py`
- `backend/database/autonomy_repository.py`
- `backend/providers/intelligence.py`

## Files to modify

- `backend/agents/registry.py`
- `backend/agents/contracts.py`
- `backend/orchestration/contracts.py`
- `backend/orchestration/engine.py`
- `backend/api/main.py`
- `apps/desktop/renderer/src/main.tsx`
- `apps/desktop/renderer/src/styles.css`
- `DEVELOPMENT_STATUS.md`
- `pyproject.toml` only if a dependency is truly required.

## Subphase sequence

1. Agent registry expansion and persistent structured messaging.
2. Master Agent state, planning, hard limits, dynamic insertion, and replanning.
3. Autonomous execution loop integrating agent runtime and tool pipeline.
4. Provider intelligence, fallback, and usage metadata.
5. Verification, memory, and approval workflow.
6. Desktop autonomous workspace and live monitor.
7. Deterministic end-to-end and security acceptance tests.
