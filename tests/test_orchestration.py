import asyncio
import tempfile

import pytest

from backend.agents.contracts import AgentExecutionRequest, AgentExecutionResult
from backend.database.repository import TaskRepository
from backend.orchestration.contracts import ObjectiveInput, TaskStatus
from backend.orchestration.engine import MasterOrchestrator
from backend.orchestration.planner import plan_objective


@pytest.fixture
def repository():
    with tempfile.TemporaryDirectory() as directory:
        yield TaskRepository(f"{directory}/tasks.db")


def make_task() -> ObjectiveInput:
    return ObjectiveInput(objective="Build a complete application and verify every implementation detail")


def test_complex_objective_creates_dependency_plan(repository) -> None:
    request = make_task()
    plan = plan_objective(request)
    assert plan.estimated_complexity == "high"
    assert len(plan.subtasks) == 3
    assert plan.subtasks[1].dependencies == (plan.subtasks[0].id,)
    assert plan.subtasks[2].dependencies == (plan.subtasks[1].id,)


@pytest.mark.asyncio
async def test_parallel_and_sequential_execution(repository) -> None:
    plan = plan_objective(make_task())
    plan.subtasks = plan.subtasks[:1]
    task = __import__('backend.orchestration.contracts', fromlist=['Task']).Task(objective=make_task().objective, plan=plan)
    repository.save_task(task)

    async def executor(request: AgentExecutionRequest) -> AgentExecutionResult:
        await asyncio.sleep(0.01)
        return AgentExecutionResult(agent_id=request.agent_id, output={"verified": True, "objective": request.objective})

    orchestrator = MasterOrchestrator(repository, executor)
    result = await orchestrator.execute(task.id)
    assert result.status == TaskStatus.COMPLETED
    assert result.final_result["status"] == "verified"


@pytest.mark.asyncio
async def test_failure_propagates(repository) -> None:
    plan = plan_objective(make_task())
    task = __import__('backend.orchestration.contracts', fromlist=['Task']).Task(objective=make_task().objective, plan=plan)
    repository.save_task(task)

    async def failing(request: AgentExecutionRequest) -> AgentExecutionResult:
        return AgentExecutionResult(agent_id=request.agent_id, status="failed", output={})

    result = await MasterOrchestrator(repository, failing).execute(task.id)
    assert result.status == TaskStatus.FAILED


@pytest.mark.asyncio
async def test_cancellation(repository) -> None:
    plan = plan_objective(make_task())
    task = __import__('backend.orchestration.contracts', fromlist=['Task']).Task(objective=make_task().objective, plan=plan)
    repository.save_task(task)
    orchestrator = MasterOrchestrator(repository)
    assert orchestrator.cancel(task.id)
    result = await orchestrator.execute(task.id)
    assert result.status == TaskStatus.CANCELLED


@pytest.mark.asyncio
async def test_retry_then_success(repository) -> None:
    plan = plan_objective(make_task())
    plan.subtasks = plan.subtasks[:1]
    task = __import__('backend.orchestration.contracts', fromlist=['Task']).Task(objective=make_task().objective, plan=plan)
    repository.save_task(task)
    attempts = 0

    async def flaky(request: AgentExecutionRequest) -> AgentExecutionResult:
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            raise RuntimeError("temporary")
        return AgentExecutionResult(agent_id=request.agent_id, output={"verified": True})

    result = await MasterOrchestrator(repository, flaky).execute(task.id)
    assert result.status == TaskStatus.COMPLETED
    assert attempts == 2


@pytest.mark.asyncio
async def test_parallel_ready_subtasks_execute_concurrently(repository) -> None:
    plan = plan_objective(make_task())
    plan.subtasks = plan.subtasks[:1]
    independent = plan.subtasks[0].model_copy(deep=True)
    independent.id = "independent-2"
    plan.subtasks.append(independent)
    task = __import__('backend.orchestration.contracts', fromlist=['Task']).Task(objective=make_task().objective, plan=plan)
    repository.save_task(task)

    active = 0
    maximum_active = 0

    async def executor(request: AgentExecutionRequest) -> AgentExecutionResult:
        nonlocal active, maximum_active
        active += 1
        maximum_active = max(maximum_active, active)
        await asyncio.sleep(0.05)
        active -= 1
        return AgentExecutionResult(agent_id=request.agent_id, output={"verified": True})

    result = await MasterOrchestrator(repository, executor).execute(task.id)
    assert result.status == TaskStatus.COMPLETED
    assert maximum_active == 2


@pytest.mark.asyncio
async def test_dependency_cycle_is_rejected(repository) -> None:
    plan = plan_objective(make_task())
    plan.subtasks = plan.subtasks[:2]
    plan.subtasks[0].dependencies = (plan.subtasks[1].id,)
    plan.subtasks[1].dependencies = (plan.subtasks[0].id,)
    task = __import__('backend.orchestration.contracts', fromlist=['Task']).Task(objective=make_task().objective, plan=plan)
    repository.save_task(task)

    with pytest.raises(ValueError, match="cycle"):
        await MasterOrchestrator(repository).execute(task.id)


def test_persistence_round_trip(repository) -> None:
    plan = plan_objective(make_task())
    task = __import__('backend.orchestration.contracts', fromlist=['Task']).Task(objective=make_task().objective, plan=plan)
    repository.save_task(task)
    assert repository.get_task(task.id).objective == task.objective
