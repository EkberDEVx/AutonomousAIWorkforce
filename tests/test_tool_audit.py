import tempfile

import pytest

from backend.database.tool_repository import ToolRepository
from backend.tools.contracts import ToolExecutionRequest
from backend.tools.pipeline import ToolPipeline
from backend.tools.registry import default_tool_registry


@pytest.mark.asyncio
async def test_audit_redacts_secret_and_records_duration() -> None:
    with tempfile.TemporaryDirectory() as directory:
        repository = ToolRepository(f"{directory}/tools.db")

        async def executor(input):
            return {"authorization": "Bearer hidden", "ok": True}

        pipeline = ToolPipeline(
            default_tool_registry(), repository,
            permissions={"filesystem.read"}, executors={"read_file": executor},
        )
        result = await pipeline.execute(ToolExecutionRequest(agent_id="coding", tool_id="read_file", input={"api_key": "hidden"}))
        assert result.status == "SUCCEEDED"
        assert result.input["api_key"] == "[REDACTED]"
        assert result.output["authorization"] == "[REDACTED]"
        assert result.duration_ms is not None
        assert len(repository.list_all()) == 1
