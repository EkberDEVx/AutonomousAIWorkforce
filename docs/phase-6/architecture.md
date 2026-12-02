# Phase 6 Architecture

Phase 6 extends Phase 4 execution and Phase 5 tool security rather than introducing a second orchestration stack.

The Master Agent owns goal analysis, state transitions, planning, delegation metadata, verification, and replan limits. Existing `MasterOrchestrator` remains responsible for persisted dependency scheduling and concurrent execution. Existing `ToolPipeline` remains the only tool invocation boundary. Existing TaskRepository and SSE infrastructure remain authoritative for task state and events.

New persistence covers agent messages, approval requests, and project memory. Provider intelligence reads existing model metadata and capability routing. No LangGraph, vector database, or second event bus was introduced.
