from datetime import datetime, timedelta, timezone

import pytest

from backend.agents.registry_phase6 import AutonomousAgentRegistry
from backend.autonomy.contracts import AgentMessage, ApprovalRequest
from backend.database.autonomy_repository import AutonomyRepository


def test_agent_discovery_and_capability_matching(tmp_path) -> None:
    registry = AutonomousAgentRegistry()
    coding = registry.select_for_capabilities(("coding", "git"))
    assert coding is not None
    assert "coding" in coding.capabilities


def test_structured_messages_persist(tmp_path) -> None:
    repository = AutonomyRepository(str(tmp_path / "phase6.db"))
    message = AgentMessage(conversation_id="conversation-1", task_id="task-1", sender_agent="master", recipient_agent="coding", message_type="TASK_ASSIGNMENT", payload={"objective": "Create files"}, correlation_id="correlation-1")
    repository.add_message(message)
    assert repository.list_messages("task-1")[0].payload["objective"] == "Create files"


def test_approval_lifecycle(tmp_path) -> None:
    repository = AutonomyRepository(str(tmp_path / "phase6.db"))
    approval = ApprovalRequest(task_id="task-1", operation="delete", description="Delete generated temporary data", requested_permissions=("filesystem.delete",), expires_at=datetime.now(timezone.utc) + timedelta(minutes=5))
    repository.add_approval(approval)
    resolved = repository.resolve_approval(approval.id, "APPROVED")
    assert resolved is not None
    assert resolved.status == "APPROVED"
