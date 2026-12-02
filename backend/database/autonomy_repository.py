import json
import sqlite3
from datetime import datetime, timezone
from typing import Literal
from contextlib import closing
from pathlib import Path
from threading import RLock

from backend.autonomy.contracts import AgentMessage, ApprovalRequest, MemoryRecord


class AutonomyRepository:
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
            connection.executescript("""
                CREATE TABLE IF NOT EXISTS agent_messages (
                    message_id TEXT PRIMARY KEY,
                    conversation_id TEXT NOT NULL,
                    task_id TEXT,
                    sender_agent TEXT NOT NULL,
                    recipient_agent TEXT NOT NULL,
                    message_type TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    correlation_id TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_messages_task ON agent_messages(task_id, timestamp);

                CREATE TABLE IF NOT EXISTS approval_requests (
                    id TEXT PRIMARY KEY,
                    task_id TEXT NOT NULL,
                    operation TEXT NOT NULL,
                    description TEXT NOT NULL,
                    permissions_json TEXT NOT NULL,
                    status TEXT NOT NULL,
                    requested_at TEXT NOT NULL,
                    expires_at TEXT NOT NULL,
                    resolved_at TEXT
                );
                CREATE INDEX IF NOT EXISTS idx_approvals_status ON approval_requests(status);

                CREATE TABLE IF NOT EXISTS project_memory (
                    id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL,
                    task_id TEXT,
                    category TEXT NOT NULL,
                    content_json TEXT NOT NULL,
                    provenance TEXT NOT NULL,
                    verified INTEGER NOT NULL,
                    created_at TEXT NOT NULL,
                    expires_at TEXT
                );
                CREATE INDEX IF NOT EXISTS idx_memory_project ON project_memory(project_id, category);
            """)
            connection.commit()

    def add_message(self, message: AgentMessage) -> AgentMessage:
        payload = message.model_dump(mode="json")
        with self._lock, closing(self._connect()) as connection:
            connection.execute("INSERT INTO agent_messages VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", (
                message.message_id, message.conversation_id, message.task_id, message.sender_agent,
                message.recipient_agent, message.message_type, json.dumps(message.payload),
                message.timestamp.isoformat(), message.correlation_id,
            ))
            connection.commit()
        return message

    def list_messages(self, task_id: str | None = None) -> list[AgentMessage]:
        with self._lock, closing(self._connect()) as connection:
            if task_id:
                rows = connection.execute("SELECT * FROM agent_messages WHERE task_id=? ORDER BY timestamp", (task_id,)).fetchall()
            else:
                rows = connection.execute("SELECT * FROM agent_messages ORDER BY timestamp").fetchall()
        return [AgentMessage.model_validate({
            "message_id": row["message_id"], "conversation_id": row["conversation_id"], "task_id": row["task_id"],
            "sender_agent": row["sender_agent"], "recipient_agent": row["recipient_agent"],
            "message_type": row["message_type"], "payload": json.loads(row["payload_json"]),
            "timestamp": row["timestamp"], "correlation_id": row["correlation_id"],
        }) for row in rows]

    def add_approval(self, approval: ApprovalRequest) -> ApprovalRequest:
        with self._lock, closing(self._connect()) as connection:
            connection.execute("INSERT INTO approval_requests VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", (
                approval.id, approval.task_id, approval.operation, approval.description,
                json.dumps(list(approval.requested_permissions)), approval.status,
                approval.requested_at.isoformat(), approval.expires_at.isoformat(),
                approval.resolved_at.isoformat() if approval.resolved_at else None,
            ))
            connection.commit()
        return approval

    def resolve_approval(self, approval_id: str, status: Literal["APPROVED", "REJECTED", "CANCELLED"]) -> ApprovalRequest | None:
        row = self.get_approval(approval_id)
        if row is None:
            return None
        with self._lock, closing(self._connect()) as connection:
            connection.execute("UPDATE approval_requests SET status=?, resolved_at=? WHERE id=?", (status, datetime.now(timezone.utc).isoformat(), approval_id))
            connection.commit()
        return self.get_approval(approval_id)

    def get_approval(self, approval_id: str) -> ApprovalRequest | None:
        with self._lock, closing(self._connect()) as connection:
            row = connection.execute("SELECT * FROM approval_requests WHERE id=?", (approval_id,)).fetchone()
        if row is None:
            return None
        return ApprovalRequest.model_validate({
            "id": row["id"], "task_id": row["task_id"], "operation": row["operation"], "description": row["description"],
            "requested_permissions": json.loads(row["permissions_json"]), "status": row["status"],
            "requested_at": row["requested_at"], "expires_at": row["expires_at"], "resolved_at": row["resolved_at"],
        })

    def list_approvals(self, status: str | None = None) -> list[ApprovalRequest]:
        with self._lock, closing(self._connect()) as connection:
            rows = connection.execute("SELECT * FROM approval_requests WHERE (? IS NULL OR status=?) ORDER BY requested_at", (status, status)).fetchall()
        return [self.get_approval(row["id"]) for row in rows if self.get_approval(row["id"])]

    def add_memory(self, memory: MemoryRecord) -> MemoryRecord:
        with self._lock, closing(self._connect()) as connection:
            connection.execute("INSERT INTO project_memory VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", (
                memory.id, memory.project_id, memory.task_id, memory.category, json.dumps(memory.content),
                memory.provenance, int(memory.verified), memory.created_at.isoformat(),
                memory.expires_at.isoformat() if memory.expires_at else None,
            ))
            connection.commit()
        return memory

    def list_memory(self, project_id: str) -> list[MemoryRecord]:
        with self._lock, closing(self._connect()) as connection:
            rows = connection.execute("SELECT * FROM project_memory WHERE project_id=? ORDER BY created_at", (project_id,)).fetchall()
        return [MemoryRecord.model_validate({
            "id": row["id"], "project_id": row["project_id"], "task_id": row["task_id"], "category": row["category"],
            "content": json.loads(row["content_json"]), "provenance": row["provenance"], "verified": bool(row["verified"]),
            "created_at": row["created_at"], "expires_at": row["expires_at"],
        }) for row in rows]
