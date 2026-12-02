import json
import sqlite3
from contextlib import closing
from pathlib import Path
from threading import RLock

from backend.orchestration.contracts import ExecutionEvent, Task


class TaskRepository:
    def __init__(self, database_path: str = "autonomous_ai_workforce.db") -> None:
        self.database_path = Path(database_path)
        self._lock = RLock()
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database_path, timeout=30)
        connection.row_factory = sqlite3.Row
        return connection

    def _initialize(self) -> None:
        with self._lock, closing(self._connect()) as connection:
            connection.executescript("""
                CREATE TABLE IF NOT EXISTS tasks (
                    id TEXT PRIMARY KEY,
                    objective TEXT NOT NULL,
                    priority TEXT NOT NULL,
                    deadline TEXT,
                    budget_json TEXT NOT NULL,
                    status TEXT NOT NULL,
                    plan_json TEXT NOT NULL,
                    final_result_json TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_tasks_status ON tasks(status);

                CREATE TABLE IF NOT EXISTS execution_events (
                    id TEXT PRIMARY KEY,
                    task_id TEXT NOT NULL,
                    subtask_id TEXT,
                    event_type TEXT NOT NULL,
                    message TEXT NOT NULL,
                    details_json TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY(task_id) REFERENCES tasks(id) ON DELETE CASCADE
                );
                CREATE INDEX IF NOT EXISTS idx_events_task ON execution_events(task_id, created_at);
            """)
            connection.commit()

    def save_task(self, task: Task) -> Task:
        payload = task.model_dump(mode="json")
        with self._lock, closing(self._connect()) as connection:
            connection.execute("""
                INSERT INTO tasks (id, objective, priority, deadline, budget_json, status, plan_json, final_result_json, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    objective=excluded.objective,
                    priority=excluded.priority,
                    deadline=excluded.deadline,
                    budget_json=excluded.budget_json,
                    status=excluded.status,
                    plan_json=excluded.plan_json,
                    final_result_json=excluded.final_result_json,
                    updated_at=excluded.updated_at
            """, (
                task.id, task.objective, task.priority, task.deadline.isoformat() if task.deadline else None,
                json.dumps(task.budget), task.status.value, json.dumps(payload["plan"]),
                json.dumps(task.final_result) if task.final_result is not None else None,
                task.created_at.isoformat(), task.updated_at.isoformat(),
            ))
            connection.commit()
        return task

    def get_task(self, task_id: str) -> Task | None:
        with self._lock, closing(self._connect()) as connection:
            row = connection.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
        if row is None:
            return None
        payload = {
            "id": row["id"], "objective": row["objective"], "priority": row["priority"],
            "deadline": row["deadline"], "budget": json.loads(row["budget_json"]),
            "status": row["status"], "plan": json.loads(row["plan_json"]),
            "final_result": json.loads(row["final_result_json"]) if row["final_result_json"] else None,
            "created_at": row["created_at"], "updated_at": row["updated_at"],
        }
        return Task.model_validate(payload)

    def list_tasks(self) -> list[Task]:
        with self._lock, closing(self._connect()) as connection:
            rows = connection.execute("SELECT id FROM tasks ORDER BY created_at DESC").fetchall()
        return [task for task_id in rows if (task := self.get_task(task_id["id"])) is not None]

    def add_event(self, event: ExecutionEvent) -> ExecutionEvent:
        with self._lock, closing(self._connect()) as connection:
            connection.execute("""
                INSERT INTO execution_events (id, task_id, subtask_id, event_type, message, details_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (event.id, event.task_id, event.subtask_id, event.event_type, event.message, json.dumps(event.details), event.created_at.isoformat()))
            connection.commit()
        return event

    def list_events(self, task_id: str) -> list[ExecutionEvent]:
        with self._lock, closing(self._connect()) as connection:
            rows = connection.execute("SELECT * FROM execution_events WHERE task_id = ? ORDER BY created_at ASC", (task_id,)).fetchall()
        return [ExecutionEvent(
            id=row["id"], task_id=row["task_id"], subtask_id=row["subtask_id"],
            event_type=row["event_type"], message=row["message"],
            details=json.loads(row["details_json"]), created_at=row["created_at"],
        ) for row in rows]
