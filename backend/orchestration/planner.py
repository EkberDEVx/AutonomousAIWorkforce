from backend.agents.registry import AGENTS
from backend.providers.contracts import ModelCapability
from backend.providers.registry import MODELS
from backend.providers.routing import select_models
from backend.orchestration.contracts import ExecutionPlan, ObjectiveInput, Subtask


def analyze_complexity(objective: str) -> str:
    words = len(objective.split())
    if words >= 35 or any(token in objective.lower() for token in ("build", "implement", "complete", "application", "system")):
        return "high"
    if words >= 12:
        return "medium"
    return "low"


def plan_objective(request: ObjectiveInput) -> ExecutionPlan:
    text = request.objective.strip()
    complexity = analyze_complexity(text)

    research = Subtask(
        objective="Understand requirements and relevant constraints",
        description=f"Analyze the objective and identify requirements, assumptions, and risks: {text}",
        required_capabilities=("research", "source_analysis"),
        priority=request.priority,
    )
    execution = Subtask(
        objective="Produce the implementation or deliverable",
        description="Execute the work described by the objective using available project context.",
        required_capabilities=("code",),
        dependencies=(research.id,),
        priority=request.priority,
        timeout_seconds=600,
    )
    testing = Subtask(
        objective="Verify deliverables against the objective",
        description="Run deterministic checks and identify conflicts or missing requirements.",
        required_capabilities=("test_execution",),
        dependencies=(execution.id,),
        priority=request.priority,
        timeout_seconds=600,
    )

    subtasks = [research, execution, testing]

    for subtask in subtasks:
        agent = next((candidate for candidate in AGENTS.values() if set(subtask.required_capabilities).intersection(candidate.capabilities)), None)
        subtask.assigned_agent = agent.id if agent else None
        required_model_capabilities: tuple[ModelCapability, ...] = (ModelCapability.TEXT,)
        if subtask.assigned_agent == "coding":
            required_model_capabilities = (ModelCapability.TEXT, ModelCapability.TOOL_CALLING)
        compatible = select_models(MODELS.values(), required_model_capabilities)
        subtask.selected_model = compatible[0].id if compatible else None

    if any(subtask.assigned_agent is None for subtask in subtasks):
        raise ValueError("No registered agent satisfies every required capability")

    return ExecutionPlan(
        subtasks=subtasks,
        estimated_complexity=complexity,
        rationale="The objective was decomposed into research, implementation, and verification stages. Independent work is limited until requirements are established.",
    )
