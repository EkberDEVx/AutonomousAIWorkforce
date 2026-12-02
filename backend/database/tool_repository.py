import sqlite3
from contextlib import closing
from pathlib import Path
from threading import RLock

from backend.tools.contracts import ToolInvocation


class ToolRepository:
    def __init__(self, database_path: str = "autonomous_ai_workforce.db") -> None:
        self.database_path = Path(database_path)
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = RLock()
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database_path, timeout=30)
        connection.row_factory = sqlite3.Row
        return connection

    def _initialize(self) -> None:
        with self._lock, closing(self._connect()) as connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS tool_invocations (
                    id TEXT PRIMARY KEY,
                    task_id TEXT,
                    agent_id TEXT NOT NULL,
                    tool_id TEXT NOT NULL,
                    status TEXT NOT NULL,
                    input_json TEXT NOT NULL,
                    output_json TEXT,
                    error TEXT,
                    environment TEXT NOT NULL,
                    started_at TEXT NOT NULL,
                    ended_at TEXT,
                    duration_ms INTEGER,
                    idempotency_key TEXT
                )
            """)
            connection.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_tool_idempotency ON tool_invocations(idempotency_key) WHERE idempotency_key IS NOT NULL")
            connection.commit()

    def save(self, invocation: ToolInvocation, idempotency_key: str | None = None) -> ToolInvocation:
        import json
        with self._lock, closing(self._connect()) as connection:
            connection.execute("""
                INSERT INTO tool_invocations (id, task_id, agent_id, tool_id, status, input_json, output_json, error, environment, started_at, ended_at, duration_ms, idempotency_key)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                invocation.id, invocation.task_id, invocation.agent_id, invocation.tool_id, invocation.status,
                json.dumps(invocation.input), json.dumps(invocation.output) if invocation.output is not None else None,
                invocation.error, invocation.environment, invocation.started_at, invocation.ended_at,
                invocation.duration_ms, idempotency_key,
            ))
            connection.commit()
        return invocation

    def find_by_idempotency(self, idempotency_key: str) -> dict[str, object] | None:
        import json
        with self._lock, closing(self._connect()) as connection:
            row = connection.execute("SELECT * FROM tool_invocations WHERE idempotency_key = ? LIMIT 1", (idempotency_key,)).fetchone()
        if row is None:
            return None
        return {
            "id": row["id"], "task_id": row["task_id"], "agent_id": row["agent_id"], "tool_id": row["tool_id"],
            "status": row["status"], "input": json.loads(row["input_json"]),
            "output": json.loads(row["output_json"]) if row["output_json"] else None,
            "error": row["error"], "environment": row["environment"], "started_at": row["started_at"],
            "ended_at": row["ended_at"], "duration_ms": row["duration_ms"],
        }

    def list_all(self, limit: int = 100) -> list[dict[str, object]]:
        import json
        with self._lock, closing(self._connect()) as connection:
            rows = connection.execute("SELECT * FROM tool_invocations ORDER BY started_at DESC LIMIT ?", (limit,)).fetchall()
        return [{**dict(row), "input": json.loads(row["input_json"]), "output": json.loads(row["output_json"]) if row["output_json"] else None} for row in rows]
