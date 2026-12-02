import asyncio
from collections import defaultdict
from collections.abc import Awaitable, Callable
from datetime import datetime, timezone

from backend.agents.contracts import AgentExecutionRequest
from backend.agents.runtime import execute_deterministic
from backend.database.repository import TaskRepository
from backend.orchestration.contracts import ExecutionEvent, SubtaskStatus, Task, TaskStatus

AgentExecutor = Callable[[AgentExecutionRequest], Awaitable[object]]


class MasterOrchestrator:
    def __init__(
        self,
        repository: TaskRepository,
        agent_executor: AgentExecutor = execute_deterministic,
    ) -> None:
        self.repository = repository
        self.agent_executor = agent_executor
        self.cancelled: set[str] = set()
        self.paused: set[str] = set()

    def _event(self, task: Task, event_type: str, message: str, subtask_id: str | None = None, details: dict[str, object] | None = None) -> None:
        self.repository.add_event(ExecutionEvent(task_id=task.id, subtask_id=subtask_id, event_type=event_type, message=message, details=details or {}))

    def cancel(self, task_id: str) -> bool:
        task = self.repository.get_task(task_id)
        if task is None:
            return False
        self.cancelled.add(task_id)
        self.paused.discard(task_id)
        task.status = TaskStatus.CANCELLED
        task.updated_at = datetime.now(timezone.utc)
        self.repository.save_task(task)
        self._event(task, "task.cancelled", "Task cancellation requested")
        return True

    def pause(self, task_id: str) -> bool:
        task = self.repository.get_task(task_id)
        if task is None or task.status not in (TaskStatus.RUNNING, TaskStatus.QUEUED, TaskStatus.PLANNED):
            return False
        self.paused.add(task_id)
        task.status = TaskStatus.PAUSED
        task.updated_at = datetime.now(timezone.utc)
        self.repository.save_task(task)
        self._event(task, "task.paused", "Task execution paused")
        return True

    def resume(self, task_id: str) -> bool:
        task = self.repository.get_task(task_id)
        if task is None or task.status != TaskStatus.PAUSED:
            return False
        self.paused.discard(task_id)
        task.status = TaskStatus.QUEUED
        task.updated_at = datetime.now(timezone.utc)
        self.repository.save_task(task)
        self._event(task, "task.resumed", "Task execution resumed")
        return True

    async def _wait_while_paused(self, task_id: str) -> None:
        while task_id in self.paused:
            await asyncio.sleep(0.05)

    async def _run_subtask(self, task: Task, subtask_id: str, dependency_outputs: dict[str, dict[str, object]]) -> dict[str, object]:
        subtask = next(item for item in task.plan.subtasks if item.id == subtask_id)
        subtask.status = SubtaskStatus.RUNNING
        subtask.error = None
        task.updated_at = datetime.now(timezone.utc)
        self.repository.save_task(task)
        self._event(task, "subtask.started", f"Started {subtask.objective}", subtask.id, {"agent": subtask.assigned_agent, "model": subtask.selected_model})

        while subtask.retry_count <= subtask.max_retries:
            if task.id in self.cancelled:
                subtask.status = SubtaskStatus.CANCELLED
                self.repository.save_task(task)
                raise asyncio.CancelledError()
            await self._wait_while_paused(task.id)

            try:
                request = AgentExecutionRequest(
                    agent_id=subtask.assigned_agent or "master",
                    objective=subtask.objective,
                    context={"description": subtask.description, "dependencies": dependency_outputs},
                )
                result = await asyncio.wait_for(self.agent_executor(request), timeout=subtask.timeout_seconds)
                if hasattr(result, "model_dump"):
                    result = result.model_dump(mode="json")
                if not isinstance(result, dict):
                    raise ValueError("Agent result must be a structured object")

                subtask.status = SubtaskStatus.VERIFYING
                self.repository.save_task(task)
                self._event(task, "subtask.verifying", "Validating agent output", subtask.id)

                if result.get("status") == "failed":
                    raise RuntimeError(str(result.get("error", "Agent reported failure")))
                output = result.get("output", result)
                if not isinstance(output, dict):
                    raise ValueError("Agent output must contain a structured object")

                subtask.status = SubtaskStatus.COMPLETED
                subtask.output = output
                self.repository.save_task(task)
                self._event(task, "subtask.completed", "Subtask completed and verified", subtask.id, {"output": output})
                return output
            except asyncio.CancelledError:
                subtask.status = SubtaskStatus.CANCELLED
                subtask.error = "Cancelled"
                self.repository.save_task(task)
                raise
            except (asyncio.TimeoutError, RuntimeError, ValueError) as error:
                subtask.retry_count += 1
                subtask.error = str(error)
                if subtask.retry_count > subtask.max_retries:
                    subtask.status = SubtaskStatus.FAILED
                    self.repository.save_task(task)
                    self._event(task, "subtask.failed", str(error), subtask.id, {"retry_count": subtask.retry_count})
                    raise RuntimeError(str(error))
                subtask.status = SubtaskStatus.QUEUED
                self.repository.save_task(task)
                self._event(task, "subtask.retry", str(error), subtask.id, {"retry_count": subtask.retry_count})

        raise RuntimeError("Subtask retry policy exhausted")

    def _validate_dependency_graph(self, task: Task) -> None:
        ids = {subtask.id for subtask in task.plan.subtasks}
        visiting: set[str] = set()
        visited: set[str] = set()

        def visit(subtask_id: str) -> None:
            if subtask_id in visiting:
                raise ValueError("Dependency graph contains a cycle")
            if subtask_id in visited:
                return
            visiting.add(subtask_id)
            subtask = next(item for item in task.plan.subtasks if item.id == subtask_id)
            unknown = set(subtask.dependencies) - ids
            if unknown:
                raise ValueError(f"Unknown dependencies: {sorted(unknown)}")
            for dependency in subtask.dependencies:
                visit(dependency)
            visiting.remove(subtask_id)
            visited.add(subtask_id)

        for subtask in task.plan.subtasks:
            visit(subtask.id)

    async def execute(self, task_id: str) -> Task:
        task = self.repository.get_task(task_id)
        if task is None:
            raise ValueError("Task not found")
        if task.status == TaskStatus.CANCELLED:
            return task
        self.cancelled.discard(task_id)
        self._validate_dependency_graph(task)
        task.status = TaskStatus.RUNNING
        task.updated_at = datetime.now(timezone.utc)
        self.repository.save_task(task)
        self._event(task, "task.started", "Master orchestrator began execution")

        completed: set[str] = set()
        failed: set[str] = set()
        outputs: dict[str, dict[str, object]] = {}
        for subtask in task.plan.subtasks:
            if subtask.status == SubtaskStatus.COMPLETED:
                completed.add(subtask.id)
                if subtask.output is not None:
                    outputs[subtask.id] = subtask.output
            elif subtask.status == SubtaskStatus.FAILED:
                failed.add(subtask.id)

        try:
            while len(completed) + len(failed) < len(task.plan.subtasks):
                if task_id in self.cancelled:
                    task.status = TaskStatus.CANCELLED
                    task.updated_at = datetime.now(timezone.utc)
                    self.repository.save_task(task)
                    return task
                await self._wait_while_paused(task_id)

                ready = [
                    subtask for subtask in task.plan.subtasks
                    if subtask.id not in completed and subtask.id not in failed
                    and all(dependency in completed for dependency in subtask.dependencies)
                ]
                if not ready:
                    blocked = [subtask for subtask in task.plan.subtasks if subtask.id not in completed and subtask.id not in failed]
                    for subtask in blocked:
                        if any(dependency in failed for dependency in subtask.dependencies):
                            subtask.status = SubtaskStatus.FAILED
                            subtask.error = "A dependency failed"
                            failed.add(subtask.id)
                            self.repository.save_task(task)
                            self._event(task, "subtask.failed", "Dependency failure propagated", subtask.id)
                    if not blocked:
                        break
                    if len(completed) + len(failed) >= len(task.plan.subtasks):
                        break
                    if all(subtask.id in failed for subtask in blocked):
                        break
                    await asyncio.sleep(0.01)
                    continue

                async def run_ready(subtask_id: str) -> tuple[str, dict[str, object] | None]:
                    subtask_dependencies = next(item for item in task.plan.subtasks if item.id == subtask_id).dependencies
                    dependency_outputs = {dependency: outputs[dependency] for dependency in subtask_dependencies}
                    try:
                        return subtask_id, await self._run_subtask(task, subtask_id, dependency_outputs)
                    except asyncio.CancelledError:
                        raise
                    except RuntimeError:
                        return subtask_id, None

                results = await asyncio.gather(*(run_ready(subtask.id) for subtask in ready))
                for subtask_id, output in results:
                    if output is None:
                        failed.add(subtask_id)
                    else:
                        completed.add(subtask_id)
                        outputs[subtask_id] = output

            if failed:
                task.status = TaskStatus.FAILED
                task.final_result = {
                    "status": "failed",
                    "completed_subtasks": sorted(completed),
                    "failed_subtasks": sorted(failed),
                    "outputs": outputs,
                }
                task.updated_at = datetime.now(timezone.utc)
                self.repository.save_task(task)
                self._event(task, "task.failed", "One or more subtasks failed", details=task.final_result)
                return task

            task.status = TaskStatus.COMPLETED
            task.final_result = {
                "status": "verified",
                "objective": task.objective,
                "deliverables": outputs,
                "missing_deliverables": [],
                "conflicts": [],
            }
            task.updated_at = datetime.now(timezone.utc)
            self.repository.save_task(task)
            self._event(task, "task.completed", "All subtasks completed and consolidated", details=task.final_result)
            return task
        except asyncio.CancelledError:
            task.status = TaskStatus.CANCELLED
            task.updated_at = datetime.now(timezone.utc)
            self.repository.save_task(task)
            raise
