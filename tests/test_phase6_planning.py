from pathlib import Path

import pytest

from backend.autonomy.master_agent import MasterAgent
from backend.autonomy.contracts import MasterState, MasterLimits
from backend.autonomy.memory import ProjectMemory
from backend.autonomy.provider_intelligence import ProviderIntelligence
from backend.autonomy.verification import VerificationEngine
from backend.autonomy.contracts import VerificationStatus
from backend.database.autonomy_repository import AutonomyRepository
from backend.orchestration.contracts import ObjectiveInput, Subtask


def test_master_goal_analysis_and_structured_plan() -> None:
    master = MasterAgent()
    analysis = master.analyze("Create a Python Fibonacci project with unit tests and a README")
    plan = master.plan(ObjectiveInput(objective="Create a Python Fibonacci project with unit tests and a README"))
    assert analysis["complexity"] in {"medium", "high"}
    assert len(plan.subtasks) == 4
    assert master.state == MasterState.PLAN_REVIEW


def test_circular_and_dynamic_task_validation() -> None:
    master = MasterAgent()
    master.analyze("Build and verify a small project")
    plan = master.plan(ObjectiveInput(objective="Build and verify a small project"))
    plan.subtasks[0].dependencies = (plan.subtasks[-1].id,)
    with pytest.raises(ValueError, match="Circular"):
        master.validate_graph(plan)


def test_dynamic_insertion_and_duplicate_rejection() -> None:
    master = MasterAgent()
    master.analyze("Implement and test a module")
    plan = master.plan(ObjectiveInput(objective="Implement and test a module"))
    insertion = Subtask(title="Debug", objective="Investigate failure", description="Debug", required_capabilities=("debugging",), dependencies=(plan.subtasks[1].id,), assigned_agent="debugging")
    master.insert_task(plan, insertion)
    with pytest.raises(ValueError, match="Duplicate"):
        master.insert_task(plan, insertion)


def test_replanning_limit() -> None:
    master = MasterAgent(limits=MasterLimits(max_replanning_iterations=1))
    master.analyze("Build and verify")
    plan = master.plan(ObjectiveInput(objective="Build and verify"))
    master.replan(plan, plan.subtasks[1].id, Subtask(title="Correction", objective="Apply correction", description="Fix", required_capabilities=("coding",), assigned_agent="coding"))
    with pytest.raises(RuntimeError, match="Maximum replanning"):
        master.replan(plan, plan.subtasks[1].id, Subtask(title="Second correction", objective="Apply correction", description="Fix", required_capabilities=("coding",), assigned_agent="coding"))


def test_project_memory_is_isolated(tmp_path) -> None:
    memory = ProjectMemory(AutonomyRepository(str(tmp_path / "memory.db")))
    memory.store("project-a", "TASK_CONTEXT", {"fact": "A"}, "test", verified=True)
    memory.store("project-b", "TASK_CONTEXT", {"fact": "B"}, "test", verified=True)
    assert [record.content["fact"] for record in memory.retrieve("project-a")] == ["A"]
    assert [record.content["fact"] for record in memory.retrieve("project-b")] == ["B"]


def test_provider_routing_and_verification(tmp_path) -> None:
    model = ProviderIntelligence().select_model(("text", "tool_calling"))
    assert model is not None
    status = VerificationEngine().verify_output({"deliverables": {"README.md": True}}, ("required files exist",), Path(tmp_path))
    assert status == VerificationStatus.SUCCESS
