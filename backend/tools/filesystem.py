import hashlib
import os
import shutil
import tempfile
from pathlib import Path

from backend.tools.security import WorkspaceSecurity


class FilesystemToolkit:
    def __init__(self, security: WorkspaceSecurity) -> None:
        self.security = security

    def read_file(self, workspace_id: str, path: str) -> dict[str, object]:
        target = self.security.resolve(workspace_id, path)
        self.security.validate_file_size(target)
        if not target.is_file():
            raise FileNotFoundError(path)
        content = target.read_text(encoding="utf-8")
        return {"path": str(target), "content": content, "size": len(content.encode("utf-8"))}

    def write_file(self, workspace_id: str, path: str, content: str, overwrite: bool = False) -> dict[str, object]:
        target = self.security.resolve(workspace_id, path)
        if target.exists() and not overwrite:
            raise FileExistsError("File exists; overwrite=true required")
        if len(content.encode("utf-8")) > self.security.max_file_bytes:
            raise ValueError("File exceeds configured size limit")
        target.parent.mkdir(parents=True, exist_ok=True)
        fd, temporary = tempfile.mkstemp(prefix=".aiw-", dir=target.parent)
        try:
            with os.fdopen(fd, "w", encoding="utf-8", newline="") as handle:
                handle.write(content)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temporary, target)
        finally:
            if os.path.exists(temporary):
                os.unlink(temporary)
        return {"path": str(target), "size": target.stat().st_size}

    def edit_file(self, workspace_id: str, path: str, old_text: str, new_text: str) -> dict[str, object]:
        target = self.security.resolve(workspace_id, path)
        content = target.read_text(encoding="utf-8")
        if old_text not in content:
            raise ValueError("Exact edit text was not found")
        return self.write_file(workspace_id, path, content.replace(old_text, new_text, 1), overwrite=True)

    def create_directory(self, workspace_id: str, path: str) -> dict[str, object]:
        target = self.security.resolve(workspace_id, path)
        target.mkdir(parents=True, exist_ok=True)
        return {"path": str(target)}

    def list_directory(self, workspace_id: str, path: str = ".") -> dict[str, object]:
        target = self.security.resolve(workspace_id, path)
        if not target.is_dir():
            raise NotADirectoryError(path)
        entries = [{"name": item.name, "directory": item.is_dir(), "size": item.stat().st_size} for item in sorted(target.iterdir(), key=lambda item: item.name)]
        return {"path": str(target), "entries": entries}

    def search_files(self, workspace_id: str, pattern: str, text: str | None = None) -> dict[str, object]:
        workspace = self.security.resolve(workspace_id, ".")
        matches = []
        for path in workspace.rglob(pattern):
            if not path.is_file():
                continue
            if path.stat().st_size > self.security.max_file_bytes:
                continue
            if text is not None:
                try:
                    if text not in path.read_text(encoding="utf-8"):
                        continue
                except UnicodeDecodeError:
                    continue
            matches.append(str(path))
        return {"matches": matches}

    def move_file(self, workspace_id: str, source: str, destination: str) -> dict[str, object]:
        source_path = self.security.resolve(workspace_id, source)
        destination_path = self.security.resolve(workspace_id, destination)
        if not source_path.is_file():
            raise FileNotFoundError(source)
        if destination_path.exists():
            raise FileExistsError("Destination exists")
        destination_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(source_path, destination_path)
        return {"source": str(source_path), "destination": str(destination_path)}

    def copy_file(self, workspace_id: str, source: str, destination: str) -> dict[str, object]:
        source_path = self.security.resolve(workspace_id, source)
        destination_path = self.security.resolve(workspace_id, destination)
        self.security.validate_file_size(source_path)
        if not source_path.is_file():
            raise FileNotFoundError(source)
        if destination_path.exists():
            raise FileExistsError("Destination exists")
        destination_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source_path, destination_path)
        return {"source": str(source_path), "destination": str(destination_path)}

    def file_metadata(self, workspace_id: str, path: str) -> dict[str, object]:
        target = self.security.resolve(workspace_id, path)
        if not target.exists():
            raise FileNotFoundError(path)
        digest = hashlib.sha256(target.read_bytes()).hexdigest() if target.is_file() else None
        return {"path": str(target), "size": target.stat().st_size, "directory": target.is_dir(), "sha256": digest}

    def delete_file(self, workspace_id: str, path: str) -> dict[str, object]:
        target = self.security.resolve(workspace_id, path)
        if not target.is_file():
            raise FileNotFoundError(path)
        target.unlink()
        return {"deleted": str(target)}
