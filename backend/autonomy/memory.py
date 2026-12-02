from datetime import datetime, timezone

from backend.autonomy.contracts import MemoryRecord
from backend.database.autonomy_repository import AutonomyRepository


class ProjectMemory:
    def __init__(self, repository: AutonomyRepository) -> None:
        self.repository = repository

    def store(self, project_id: str, category: str, content: dict[str, object], provenance: str, task_id: str | None = None, verified: bool = False) -> MemoryRecord:
        if project_id.strip() == "":
            raise ValueError("Project ID is required")
        record = MemoryRecord(project_id=project_id, task_id=task_id, category=category, content=content, provenance=provenance, verified=verified)
        return self.repository.add_memory(record)

    def retrieve(self, project_id: str) -> list[MemoryRecord]:
        records = self.repository.list_memory(project_id)
        now = datetime.now(timezone.utc)
        return [record for record in records if record.expires_at is None or record.expires_at > now]
