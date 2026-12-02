from backend.database.repository import TaskRepository
from backend.orchestration.contracts import ObjectiveInput, Task
from backend.orchestration.engine import MasterOrchestrator
from backend.orchestration.planner import plan_objective


class OrchestrationService:
    def __init__(self, repository: TaskRepository, orchestrator: MasterOrchestrator) -> None:
        self.repository = repository
        self.orchestrator = orchestrator

    def create_task(self, request: ObjectiveInput) -> Task:
        plan = plan_objective(request)
        task = Task(objective=request.objective, priority=request.priority, deadline=request.deadline, budget=request.budget, plan=plan)
        self.repository.save_task(task)
        self.orchestrator._event(task, "task.created", "Structured execution plan created")
        return task
