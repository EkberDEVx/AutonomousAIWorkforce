# Execution Lifecycle

The Master Agent states are persisted in memory and exposed through API/UI state: ANALYZING, PLANNING, PLAN_REVIEW, EXECUTING, MONITORING, REPLANNING, VERIFYING, COMPLETED, FAILED, WAITING_FOR_APPROVAL, and CANCELLED.

The execution cycle observes existing task/subtask state, delegates ready work through the existing scheduler, verifies each output, propagates failures, and transitions into replan/failed/completed states. Hard limits cover planning, replanning, delegation depth, concurrency, retries, execution duration, and configured budgets.
