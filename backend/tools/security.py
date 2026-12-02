import re
from pathlib import Path


class WorkspaceSecurity:
    def __init__(self, allowed_roots: list[str] | None = None, max_file_bytes: int = 25 * 1024 * 1024) -> None:
        self.allowed_roots = [Path(root).resolve() for root in (allowed_roots or [str(Path.cwd())])]
        self.max_file_bytes = max_file_bytes

    def resolve(self, workspace_id: str, requested: str) -> Path:
        workspace = next((root for root in self.allowed_roots if workspace_id == root.name), None)
        if workspace is None:
            raise PermissionError("Workspace is not allowlisted")
        candidate = (workspace / requested).resolve()
        if candidate != workspace and workspace not in candidate.parents:
            raise PermissionError("Path traversal blocked")
        return candidate

    def validate_file_size(self, path: Path) -> None:
        if path.exists() and path.stat().st_size > self.max_file_bytes:
            raise ValueError("File exceeds configured size limit")


SECRET_PATTERN = re.compile(r"(?i)(api[_-]?key|password|secret|token|authorization)", re.IGNORECASE)


def redact(value: object) -> object:
    if isinstance(value, dict):
        return {key: "[REDACTED]" if SECRET_PATTERN.search(str(key)) else redact(item) for key, item in value.items()}
    if isinstance(value, list):
        return [redact(item) for item in value]
    if isinstance(value, str):
        return SECRET_PATTERN.sub("[REDACTED]", value)
    return value
