import asyncio
import shutil
from pathlib import Path


class GitToolkit:
    def __init__(self, allowed_roots: list[str]) -> None:
        self.allowed_roots = [Path(root).resolve() for root in allowed_roots]

    def _repo(self, workspace_id: str) -> Path:
        repo = next((root for root in self.allowed_roots if workspace_id == root.name), None)
        if repo is None:
            raise PermissionError("Git workspace is not allowlisted")
        if not (repo / ".git").exists():
            raise ValueError("Workspace is not a Git repository")
        return repo

    async def _run(self, workspace_id: str, arguments: list[str]) -> dict[str, object]:
        repo = self._repo(workspace_id)
        executable = shutil.which("git") or r"C:\Program Files\Git\cmd\git.exe"
        process = await asyncio.create_subprocess_exec(executable, *arguments, cwd=repo, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
        stdout, stderr = await process.communicate()
        if process.returncode != 0:
            raise RuntimeError(stderr.decode("utf-8", "replace").strip() or "Git command failed")
        return {"stdout": stdout.decode("utf-8", "replace"), "stderr": stderr.decode("utf-8", "replace"), "returncode": process.returncode}

    async def status(self, input: dict[str, object]) -> dict[str, object]:
        return await self._run(str(input["workspace_id"]), ["status", "--short", "--branch"])

    async def diff(self, input: dict[str, object]) -> dict[str, object]:
        return await self._run(str(input["workspace_id"]), ["diff", "--stat", "--", "."])

    async def log(self, input: dict[str, object]) -> dict[str, object]:
        limit = max(1, min(int(input.get("limit", 10)), 100))
        return await self._run(str(input["workspace_id"]), ["log", f"-{limit}", "--oneline"])

    async def branch(self, input: dict[str, object]) -> dict[str, object]:
        return await self._run(str(input["workspace_id"]), ["branch", "--show-current"])

    async def create_branch(self, input: dict[str, object]) -> dict[str, object]:
        name = str(input["name"])
        if name.startswith("-") or "/" in name and ".." in name:
            raise ValueError("Invalid branch name")
        return await self._run(str(input["workspace_id"]), ["switch", "-c", name])

    async def add(self, input: dict[str, object]) -> dict[str, object]:
        paths = input.get("paths", ["."])
        if not isinstance(paths, list) or not all(isinstance(path, str) and not Path(path).is_absolute() for path in paths):
            raise ValueError("Paths must be workspace-relative")
        return await self._run(str(input["workspace_id"]), ["add", "--", *paths])

    async def commit(self, input: dict[str, object]) -> dict[str, object]:
        message = str(input["message"])
        if not message.strip():
            raise ValueError("Commit message is required")
        if "\n" in message:
            raise ValueError("Commit message must be single-line")
        return await self._run(str(input["workspace_id"]), ["commit", "-m", message])

    async def checkout(self, input: dict[str, object]) -> dict[str, object]:
        name = str(input["name"])
        if name.startswith("-"):
            raise ValueError("Invalid branch name")
        return await self._run(str(input["workspace_id"]), ["checkout", name])
