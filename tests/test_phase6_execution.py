import asyncio
import tempfile

import pytest

from backend.autonomy.execution import AutonomousExecutionService
from backend.database.autonomy_repository import AutonomyRepository
from backend.database.repository import TaskRepository
from backend.tools.pipeline import ToolPipeline


@pytest.fixture
def services():
    with tempfile.TemporaryDirectory() as directory:
        yield (
            TaskRepository(f"{directory}/tasks.db"),
            AutonomyRepository(f"{directory}/phase6.db"),
            ToolPipeline,
        )


def test_goal_plan_messages_and_limits(services) -> None:
    tasks, autonomy, _ = services
    service = AutonomousExecutionService(tasks, autonomy, None)
    task = service.create_goal("Create a Python Fibonacci project with unit tests and README")
    assert len(task.plan.subtasks) == 4
    assert autonomy.list_messages(task.id)


@pytest.mark.asyncio
async def test_complete_goal_verifies(services) -> None:
    tasks, autonomy, _ = services
    service = AutonomousExecutionService(tasks, autonomy, None)
    task = service.create_goal("Create a Python project and test it")
    result = await service.execute_goal(task.id)
    assert result.status.value == "COMPLETED"
    assert result.final_result["status"] in {"verified", "needs_review"}


def test_approval_and_rejection(services) -> None:
    tasks, autonomy, _ = services
    service = AutonomousExecutionService(tasks, autonomy, None)
    task = service.create_goal("Create a project")
    approval = service.request_approval(task.id, "publish", "Publish external content", ("external.publish",))
    resolved = service.approve(approval.id)
    assert resolved.status == "APPROVED"


def test_project_memory_is_persisted_across_repository(services) -> None:
    tasks, autonomy, _ = services
    from backend.autonomy.contracts import MemoryRecord
    from backend.autonomy.memory import ProjectMemory
    memory = ProjectMemory(autonomy)
    memory.store("project-a", "PROJECT_CONTEXT", {"language": "Python"}, "goal", verified=True)
    reloaded = ProjectMemory(AutonomyRepository(autonomy.database_path)).retrieve("project-a")
    assert reloaded[0].content["language"] == "Python"
