import asyncio
from datetime import datetime, timedelta, timezone

from backend.agents.registry_phase6 import AutonomousAgentRegistry
from backend.autonomy.contracts import AgentMessage, ApprovalRequest, MasterLimits, MasterState
from backend.autonomy.master_agent import MasterAgent
from backend.autonomy.verification import VerificationEngine
from backend.database.autonomy_repository import AutonomyRepository
from backend.database.repository import TaskRepository
from backend.orchestration.contracts import ObjectiveInput, SubtaskStatus, Task, TaskStatus
from backend.orchestration.service import OrchestrationService
from backend.orchestration.engine import MasterOrchestrator


class ApprovalRequiredError(PermissionError):
    pass


class AutonomousExecutionService:
    def __init__(
        self,
        task_repository: TaskRepository,
        autonomy_repository: AutonomyRepository,
        tool_pipeline: object,
        limits: MasterLimits | None = None,
    ) -> None:
        self.task_repository = task_repository
        self.autonomy_repository = autonomy_repository
        self.tool_pipeline = tool_pipeline
        self.limits = limits or MasterLimits()
        self.agent_registry = AutonomousAgentRegistry()
        self.master = MasterAgent(self.agent_registry, self.limits)
        self.orchestrator = MasterOrchestrator(task_repository)
        self.service = OrchestrationService(task_repository, self.orchestrator)
        self.verifier = VerificationEngine()
        self.cancelled: set[str] = set()

    def create_goal(self, objective: str, project_id: str = "default", budget: dict[str, float] | None = None) -> Task:
        analysis = self.master.analyze(objective)
        request = ObjectiveInput(objective=objective, budget=budget or {})
        plan = self.master.plan(request)
        task = self.service.create_task(request)
        task.plan = plan
        self.task_repository.save_task(task)
        conversation_id = f"goal-{task.id}"
        self.autonomy_repository.add_message(AgentMessage(
            conversation_id=conversation_id, task_id=task.id, sender_agent="master", recipient_agent="master",
            message_type="TASK_ASSIGNMENT", payload={"analysis": analysis, "project_id": project_id, "limits": self.limits.model_dump()},
            correlation_id=task.id,
        ))
        for subtask in plan.subtasks:
            agent = subtask.assigned_agent or "master"
            self.autonomy_repository.add_message(AgentMessage(
                conversation_id=conversation_id, task_id=task.id, sender_agent="master", recipient_agent=agent,
                message_type="TASK_ASSIGNMENT", payload={"subtask_id": subtask.id, "objective": subtask.objective, "required_tools": list(subtask.required_tools)},
                correlation_id=subtask.id,
            ))
        return task

    def request_approval(self, task_id: str, operation: str, description: str, permissions: tuple[str, ...], ttl_seconds: int = 300) -> ApprovalRequest:
        approval = ApprovalRequest(task_id=task_id, operation=operation, description=description, requested_permissions=permissions, expires_at=datetime.now(timezone.utc) + timedelta(seconds=ttl_seconds))
        self.autonomy_repository.add_approval(approval)
        self.master.transition(MasterState.WAITING_FOR_APPROVAL)
        return approval

    def approve(self, approval_id: str) -> ApprovalRequest:
        approval = self.autonomy_repository.resolve_approval(approval_id, "APPROVED")
        if approval is None:
            raise KeyError("Approval request not found")
        if datetime.now(timezone.utc) >= approval.expires_at:
            self.autonomy_repository.resolve_approval(approval_id, "EXPIRED")
            raise TimeoutError("Approval request expired")
        self.master.transition(MasterState.MONITORING)
        return approval

    def reject(self, approval_id: str) -> ApprovalRequest:
        approval = self.autonomy_repository.resolve_approval(approval_id, "REJECTED")
        if approval is None:
            raise KeyError("Approval request not found")
        self.master.transition(MasterState.MONITORING)
        return approval

    async def execute_goal(self, task_id: str) -> Task:
        task = self.task_repository.get_task(task_id)
        if task is None:
            raise KeyError("Task not found")
        if task_id in self.cancelled:
            task.status = TaskStatus.CANCELLED
            self.task_repository.save_task(task)
            return task
        self.master.transition(MasterState.EXECUTING)
        started = datetime.now(timezone.utc)
        try:
            task = await asyncio.wait_for(self.orchestrator.execute(task_id), timeout=self.limits.max_execution_seconds)
        except asyncio.TimeoutError:
            task.status = TaskStatus.FAILED
            task.final_result = {"status": "failed", "reason": "maximum execution duration reached"}
            self.task_repository.save_task(task)
            self.master.transition(MasterState.FAILED)
            return task

        if task.status == TaskStatus.COMPLETED:
            self.master.transition(MasterState.MONITORING)
            self.master.transition(MasterState.VERIFYING)
            verification = {}
            for subtask in task.plan.subtasks:
                if subtask.output is None:
                    status = "BLOCKED"
                else:
                    status = self.verifier.verify_output(subtask.output, subtask.verification_criteria).value
                verification[subtask.id] = status
            failed = [status for status in verification.values() if status in {"FAILED", "BLOCKED"}]
            task.final_result = {
                "status": "verified" if not failed else "needs_review",
                "deliverables": task.final_result.get("deliverables", {}) if task.final_result else {},
                "verification": verification,
                "execution_started_at": started.isoformat(),
                "execution_finished_at": datetime.now(timezone.utc).isoformat(),
            }
            self.task_repository.save_task(task)
            if failed:
                self.master.transition(MasterState.REPLANNING)
                self.master.transition(MasterState.PLAN_REVIEW)
            else:
                self.master.transition(MasterState.COMPLETED)
        else:
            self.master.transition(MasterState.FAILED)
        return task

    def cancel_goal(self, task_id: str) -> bool:
        self.cancelled.add(task_id)
        cancelled = self.orchestrator.cancel(task_id)
        if cancelled:
            self.autonomy_repository.add_message(AgentMessage(
                conversation_id=f"goal-{task_id}", task_id=task_id, sender_agent="master", recipient_agent="*",
                message_type="CANCELLATION", payload={"reason": "User requested cancellation"}, correlation_id=task_id,
            ))
            self.master.transition(MasterState.CANCELLED)
        return cancelled
