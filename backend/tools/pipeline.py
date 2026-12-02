import asyncio
import time
from datetime import datetime, timezone
from uuid import uuid4

from backend.database.tool_repository import ToolRepository
from backend.tools.contracts import ToolExecutionRequest, ToolInvocation
from backend.tools.registry import ToolRegistry
from backend.tools.security import redact


class ToolExecutionError(RuntimeError):
    pass


class ToolPipeline:
    def __init__(
        self,
        registry: ToolRegistry,
        repository: ToolRepository,
        permissions: set[str] | None = None,
        executors: dict[str, object] | None = None,
    ) -> None:
        self.registry = registry
        self.repository = repository
        self.permissions = permissions if permissions is not None else {"filesystem.read", "filesystem.write", "git.read", "git.write", "document.write", "browser.navigate"}
        self.executors = executors or {}
        self._active: dict[str, bool] = {}

    def cancel(self, execution_id: str) -> None:
        self._active[execution_id] = False

    async def execute(self, request: ToolExecutionRequest) -> ToolInvocation:
        definition = self.registry.get(request.tool_id)
        missing = [permission.value for permission in definition.required_permissions if permission.value not in self.permissions]
        if missing:
            raise PermissionError(f"Missing tool permissions: {', '.join(missing)}")
        executor = self.executors.get(request.tool_id)
        if executor is None:
            raise ToolExecutionError(f"Tool executor unavailable: {request.tool_id}")

        if request.idempotency_key:
            existing = self.repository.find_by_idempotency(request.idempotency_key)
            if existing is not None:
                return ToolInvocation.model_validate(existing)

        safe_input = redact(request.input)
        invocation = ToolInvocation(
            id=str(uuid4()), task_id=request.task_id, agent_id=request.agent_id,
            tool_id=request.tool_id, status="RUNNING", input=safe_input,
            environment=definition.environment, started_at=datetime.now(timezone.utc).isoformat(),
        )
        self._active[invocation.id] = True
        started = time.monotonic()
        try:
            output = await executor(request.input)
            if not isinstance(output, dict):
                raise ToolExecutionError("Tool output validation failed: expected structured object")
            safe_output = redact(output)
            invocation.status = "SUCCEEDED"
            invocation.output = safe_output
        except asyncio.CancelledError:
            invocation.status = "CANCELLED"
            invocation.error = "Execution cancelled"
            raise
        except Exception as error:
            invocation.status = "FAILED"
            invocation.error = str(error)
        finally:
            elapsed = int((time.monotonic() - started) * 1000)
            invocation.ended_at = datetime.now(timezone.utc).isoformat()
            invocation.duration_ms = elapsed
            self.repository.save(invocation, request.idempotency_key)
            self._active.pop(invocation.id, None)
        return invocation
