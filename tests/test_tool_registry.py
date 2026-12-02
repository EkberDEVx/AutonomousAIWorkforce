import asyncio

import pytest

from backend.database.tool_repository import ToolRepository
from backend.tools.contracts import ToolExecutionRequest
from backend.tools.pipeline import ToolPipeline
from backend.tools.registry import default_tool_registry


@pytest.mark.asyncio
async def test_registry_discovery_and_permission(tmp_path) -> None:
    registry = default_tool_registry()
    assert "read_file" in {tool.id for tool in registry.discover()}
    pipeline = ToolPipeline(registry, ToolRepository(str(tmp_path / "tools.db")), permissions=set(), executors={"read_file": lambda input: asyncio.sleep(0)})
    with pytest.raises(PermissionError, match="filesystem.read"):
        await pipeline.execute(ToolExecutionRequest(agent_id="test", tool_id="read_file"))


@pytest.mark.asyncio
async def test_duplicate_idempotency(tmp_path) -> None:
    registry = default_tool_registry()
    calls = 0

    async def executor(input):
        nonlocal calls
        calls += 1
        return {"ok": True}

    pipeline = ToolPipeline(registry, ToolRepository(str(tmp_path / "tools.db")), permissions={"filesystem.read"}, executors={"read_file": executor})
    first = await pipeline.execute(ToolExecutionRequest(agent_id="test", tool_id="read_file", idempotency_key="same"))
    second = await pipeline.execute(ToolExecutionRequest(agent_id="test", tool_id="read_file", idempotency_key="same"))
    assert calls == 1
    assert first.status == "SUCCEEDED"
    assert second.status == "SUCCEEDED"
