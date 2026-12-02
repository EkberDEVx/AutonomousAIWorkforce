from datetime import datetime, timezone

from backend.agents.registry_phase6 import AutonomousAgentRegistry
from backend.autonomy.contracts import MasterLimits, MasterState
from backend.orchestration.contracts import ObjectiveInput, ExecutionPlan, Subtask


class MasterAgent:
    def __init__(self, agent_registry: AutonomousAgentRegistry | None = None, limits: MasterLimits | None = None) -> None:
        self.registry = agent_registry or AutonomousAgentRegistry()
        self.limits = limits or MasterLimits()
        self.state = MasterState.ANALYZING
        self.planning_iterations = 0
        self.replanning_iterations = 0
        self.started_at: datetime | None = None

    def transition(self, state: MasterState) -> MasterState:
        allowed = {
            MasterState.ANALYZING: {MasterState.PLANNING, MasterState.FAILED, MasterState.CANCELLED},
            MasterState.PLANNING: {MasterState.PLAN_REVIEW, MasterState.FAILED, MasterState.CANCELLED},
            MasterState.PLAN_REVIEW: {MasterState.EXECUTING, MasterState.REPLANNING, MasterState.WAITING_FOR_APPROVAL, MasterState.FAILED, MasterState.CANCELLED},
            MasterState.EXECUTING: {MasterState.MONITORING, MasterState.WAITING_FOR_APPROVAL, MasterState.FAILED, MasterState.CANCELLED},
            MasterState.MONITORING: {MasterState.VERIFYING, MasterState.REPLANNING, MasterState.WAITING_FOR_APPROVAL, MasterState.COMPLETED, MasterState.FAILED, MasterState.CANCELLED},
            MasterState.REPLANNING: {MasterState.PLAN_REVIEW, MasterState.FAILED, MasterState.CANCELLED},
            MasterState.VERIFYING: {MasterState.COMPLETED, MasterState.REPLANNING, MasterState.FAILED, MasterState.CANCELLED},
            MasterState.WAITING_FOR_APPROVAL: {MasterState.EXECUTING, MasterState.MONITORING, MasterState.CANCELLED, MasterState.FAILED},
            MasterState.COMPLETED: set(),
            MasterState.FAILED: set(),
            MasterState.CANCELLED: set(),
        }
        if state not in allowed[self.state]:
            raise ValueError(f"Invalid Master Agent transition: {self.state.value} -> {state.value}")
        self.state = state
        return state

    def analyze(self, objective: str) -> dict[str, object]:
        if not objective or len(objective.strip()) < 3:
            raise ValueError("A high-level objective is required")
        self.transition(MasterState.PLANNING)
        words = objective.lower().split()
        indicators = {"build", "create", "implement", "application", "project", "system", "test", "fibonacci"}
        complexity = "high" if len(words) >= 20 or indicators.intersection(words) else "medium" if len(words) >= 8 else "low"
        self.started_at = datetime.now(timezone.utc)
        return {"complexity": complexity, "expected_deliverables": ["structured_plan", "verified_artifacts", "final_report"], "constraints": ["workspace_allowlist", "tool_permissions", "execution_budget"]}

    def plan(self, request: ObjectiveInput) -> ExecutionPlan:
        if self.planning_iterations >= self.limits.max_planning_iterations:
            raise RuntimeError("Maximum planning iterations reached")
        self.planning_iterations += 1
        text = request.objective.strip()

        architecture = Subtask(
            title="Define implementation structure",
            objective="Convert the objective into a concrete implementation structure",
            description=text,
            required_capabilities=("architecture",),
            required_tools=("read_file", "write_file", "generate_markdown"),
            execution_strategy="parallel",
            assigned_agent="software_architect",
            expected_output={"schema": "architecture-plan", "deliverable": "implementation structure"},
            verification_criteria=("architecture plan is structured", "required files are identified"),
        )
        coding = Subtask(
            title="Implement deliverables",
            objective="Create the requested project files and implementation",
            description=text,
            required_capabilities=("coding", "git"),
            required_tools=("read_file", "write_file", "edit_file", "python_execute", "git_status"),
            dependencies=(architecture.id,),
            execution_strategy="sequential",
            assigned_agent="coding",
            expected_output={"schema": "file-artifacts", "deliverable": "project files"},
            verification_criteria=("required files exist", "project syntax is valid"),
        )
        testing = Subtask(
            title="Test implementation",
            objective="Execute tests and verify implementation behavior",
            description="Run deterministic tests against the implemented deliverables.",
            required_capabilities=("testing", "test_execution"),
            required_tools=("read_file", "python_execute", "search_files"),
            dependencies=(coding.id,),
            execution_strategy="sequential",
            assigned_agent="testing",
            expected_output={"schema": "test-report", "deliverable": "test result"},
            verification_criteria=("tests execute", "test exit code is zero"),
        )
        qa = Subtask(
            title="Perform independent QA",
            objective="Verify all acceptance criteria and identify incomplete work",
            description="Review artifacts and test results before final delivery.",
            required_capabilities=("quality_assurance", "verification"),
            required_tools=("read_file", "file_metadata", "search_files"),
            dependencies=(testing.id,),
            execution_strategy="sequential",
            assigned_agent="quality_assurance",
            expected_output={"schema": "qa-result", "deliverable": "verification result"},
            verification_criteria=("objective is satisfied", "no required deliverable is missing"),
        )

        words = text.lower().split()
        complexity = "high" if len(words) >= 20 or {"build", "create", "implement", "application", "project", "system", "test", "fibonacci"}.intersection(words) else "medium" if len(words) >= 8 else "low"
        plan = ExecutionPlan(subtasks=[architecture, coding, testing, qa], estimated_complexity=complexity, rationale="The Master Agent decomposed the goal into architecture, implementation, testing, and independent QA.")
        self.transition(MasterState.PLAN_REVIEW)
        return plan

    def insert_task(self, plan: ExecutionPlan, subtask: Subtask) -> ExecutionPlan:
        ids = {task.id for task in plan.subtasks}
        if subtask.id in ids:
            raise ValueError("Duplicate task ID rejected")
        unknown = set(subtask.dependencies) - ids
        if unknown:
            raise ValueError(f"Unknown dependencies: {sorted(unknown)}")
        subtask.parent_task_id = plan.subtasks[0].parent_task_id
        plan.subtasks.append(subtask)
        self.validate_graph(plan)
        return plan

    def validate_graph(self, plan: ExecutionPlan) -> None:
        ids = {task.id for task in plan.subtasks}
        visiting: set[str] = set()
        visited: set[str] = set()

        def visit(task_id: str) -> None:
            if task_id in visiting:
                raise ValueError("Circular dependency detected")
            if task_id in visited:
                return
            visiting.add(task_id)
            task = next(item for item in plan.subtasks if item.id == task_id)
            unknown = set(task.dependencies) - ids
            if unknown:
                raise ValueError(f"Unknown dependencies: {sorted(unknown)}")
            for dependency in task.dependencies:
                visit(dependency)
            visiting.remove(task_id)
            visited.add(task_id)

        for task in plan.subtasks:
            visit(task.id)

    def replan(self, plan: ExecutionPlan, blocked_task_id: str, correction: Subtask) -> ExecutionPlan:
        if self.replanning_iterations >= self.limits.max_replanning_iterations:
            raise RuntimeError("Maximum replanning iterations reached")
        self.replanning_iterations += 1
        blocked = next((task for task in plan.subtasks if task.id == blocked_task_id), None)
        if blocked is None:
            raise ValueError("Blocked task not found")
        correction.status = blocked.status
        correction.retry_count = blocked.retry_count
        correction.parent_task_id = blocked.parent_task_id
        replacement_id = correction.id
        plan.subtasks = [task for task in plan.subtasks if task.id != blocked_task_id]
        for task in plan.subtasks:
            task.dependencies = tuple(replacement_id if dependency == blocked_task_id else dependency for dependency in task.dependencies)
        plan.subtasks.append(correction)
        self.validate_graph(plan)
        return plan
