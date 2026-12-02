import asyncio

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from backend.providers.registry import MODELS, PROVIDERS, get_provider_status
from backend.agents.registry import AGENTS
from backend.database.repository import TaskRepository
from backend.orchestration.contracts import ObjectiveInput, Task, TaskStatus
from backend.orchestration.engine import MasterOrchestrator
from backend.orchestration.service import OrchestrationService
from backend.orchestration.streaming import task_event_stream
from backend.tools.contracts import ToolExecutionRequest
from backend.tools.pipeline import ToolExecutionError
from backend.tools.service import ToolService
from backend.autonomy.execution import AutonomousExecutionService
from backend.database.autonomy_repository import AutonomyRepository
from backend.autonomy.contracts import AgentMessage, MemoryRecord

app = FastAPI(
    title="Autonomous AI Workforce",
    version="0.1.0",
    docs_url="/docs",
    redoc_url=None,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5173", "http://localhost:5173"],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Accept", "Content-Type"],
)


repository = TaskRepository()
orchestrator = MasterOrchestrator(repository)
service = OrchestrationService(repository, orchestrator)
tool_service = ToolService()
autonomy_repository = AutonomyRepository()
autonomous_service = AutonomousExecutionService(repository, autonomy_repository, tool_service.pipeline)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "healthy", "phase": "6"}


@app.get("/api/providers")
async def providers() -> list[dict[str, object]]:
    return [
        {
            "id": provider.id,
            "name": provider.name,
            "requires_api_key": provider.requires_api_key,
            "status": get_provider_status(provider.id, set()).value,
        }
        for provider in PROVIDERS.values()
    ]


@app.get("/api/models")
async def models() -> list[dict[str, object]]:
    return [model.model_dump(mode="json") for model in MODELS.values()]


@app.get("/api/agents")
async def agents() -> list[dict[str, object]]:
    return [agent.model_dump(mode="json") for agent in AGENTS.values()]


@app.post("/api/tasks", status_code=201)
async def create_task(request: ObjectiveInput) -> Task:
    return service.create_task(request)


@app.get("/api/tasks")
async def list_tasks() -> list[Task]:
    return repository.list_tasks()


@app.get("/api/tasks/{task_id}")
async def get_task(task_id: str) -> Task:
    task = repository.get_task(task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@app.post("/api/tasks/{task_id}/execute")
async def execute_task(task_id: str) -> Task:
    task = repository.get_task(task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    if task.status in (TaskStatus.COMPLETED, TaskStatus.FAILED, TaskStatus.CANCELLED):
        return task
    task.status = TaskStatus.QUEUED
    task.updated_at = task.updated_at
    repository.save_task(task)
    asyncio.create_task(orchestrator.execute(task_id))
    return repository.get_task(task_id) or task


@app.post("/api/tasks/{task_id}/cancel")
async def cancel_task(task_id: str) -> Task:
    if not orchestrator.cancel(task_id):
        raise HTTPException(status_code=404, detail="Task not found")
    return repository.get_task(task_id) or raise_task_not_found()


def raise_task_not_found() -> Task:
    raise HTTPException(status_code=404, detail="Task not found")


@app.post("/api/tasks/{task_id}/pause")
async def pause_task(task_id: str) -> Task:
    if not orchestrator.pause(task_id):
        raise HTTPException(status_code=409, detail="Task cannot be paused")
    return repository.get_task(task_id) or raise_task_not_found()


@app.post("/api/tasks/{task_id}/resume")
async def resume_task(task_id: str) -> Task:
    if not orchestrator.resume(task_id):
        raise HTTPException(status_code=409, detail="Task cannot be resumed")
    asyncio.create_task(orchestrator.execute(task_id))
    return repository.get_task(task_id) or raise_task_not_found()


@app.get("/api/tools")
async def discover_tools() -> list[dict[str, object]]:
    return [tool.model_dump(mode="json") for tool in tool_service.registry.discover()]


@app.get("/api/tools/executions")
async def tool_executions(limit: int = 100) -> list[dict[str, object]]:
    return tool_service.repository.list_all(limit=max(1, min(limit, 500)))


@app.post("/api/tools/execute")
async def execute_tool(request: ToolExecutionRequest) -> dict[str, object]:
    try:
        result = await tool_service.pipeline.execute(request)
        return result.model_dump(mode="json")
    except (PermissionError, KeyError, ToolExecutionError, ValueError) as error:
        raise HTTPException(status_code=400, detail=str(error))


@app.post("/api/tools/executions/{execution_id}/cancel")
async def cancel_tool_execution(execution_id: str) -> dict[str, str]:
    tool_service.pipeline.cancel(execution_id)
    return {"execution_id": execution_id, "status": "cancel_requested"}


@app.post("/api/autonomy/goals", status_code=201)
async def create_autonomous_goal(request: ObjectiveInput) -> dict[str, object]:
    task = autonomous_service.create_goal(request.objective, budget=request.budget)
    return {"task_id": task.id, "master_state": autonomous_service.master.state.value, "plan": task.plan.model_dump(mode="json")}


@app.post("/api/autonomy/goals/{task_id}/execute")
async def execute_autonomous_goal(task_id: str) -> dict[str, object]:
    task = await autonomous_service.execute_goal(task_id)
    return {"task": task.model_dump(mode="json"), "master_state": autonomous_service.master.state.value}


@app.post("/api/autonomy/goals/{task_id}/cancel")
async def cancel_autonomous_goal(task_id: str) -> dict[str, object]:
    if not autonomous_service.cancel_goal(task_id):
        raise HTTPException(status_code=404, detail="Goal not found")
    return {"task_id": task_id, "master_state": autonomous_service.master.state.value}


@app.get("/api/autonomy/agents")
async def autonomy_agents() -> list[dict[str, object]]:
    return [agent.model_dump(mode="json") for agent in autonomous_service.agent_registry.discover()]


@app.get("/api/autonomy/messages")
async def autonomy_messages(task_id: str | None = None) -> list[dict[str, object]]:
    return [message.model_dump(mode="json") for message in autonomy_repository.list_messages(task_id)]


@app.get("/api/autonomy/approvals")
async def autonomy_approvals(status: str | None = None) -> list[dict[str, object]]:
    return [approval.model_dump(mode="json") for approval in autonomy_repository.list_approvals(status)]


@app.post("/api/autonomy/approvals/{approval_id}/{action}")
async def resolve_autonomy_approval(approval_id: str, action: str) -> dict[str, object]:
    if action not in {"approve", "reject"}:
        raise HTTPException(status_code=400, detail="Action must be approve or reject")
    approval = autonomous_service.approve(approval_id) if action == "approve" else autonomous_service.reject(approval_id)
    return approval.model_dump(mode="json")


@app.get("/api/tasks/{task_id}/events")
async def task_events(task_id: str) -> StreamingResponse:
    if repository.get_task(task_id) is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return StreamingResponse(task_event_stream(repository, task_id), media_type="text/event-stream")
