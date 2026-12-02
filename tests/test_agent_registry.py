import pytest

from backend.agents.contracts import AgentExecutionRequest
from backend.agents.registry import AGENTS
from backend.agents.runtime import execute_deterministic


def test_initial_agent_registry_isolated_by_role() -> None:
    assert set(AGENTS) >= {"master", "research", "coding", "testing"}
    assert AGENTS["coding"].role == "software_development"


@pytest.mark.asyncio
async def test_deterministic_agent_execution() -> None:
    result = await execute_deterministic(AgentExecutionRequest(agent_id="testing", objective="Verify health endpoint"))
    assert result.status == "completed"
    assert result.output["verified"] is True
