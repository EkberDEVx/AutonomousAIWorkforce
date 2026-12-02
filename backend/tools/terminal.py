import asyncio
import os
import shutil
from pathlib import Path


class TerminalExecutionError(RuntimeError):
    pass


class TerminalToolkit:
    def __init__(self, allowed_roots: list[str], timeout_seconds: int = 120) -> None:
        self.allowed_roots = [Path(root).resolve() for root in allowed_roots]
        self.timeout_seconds = timeout_seconds
        self.allowed_commands = {"python", "python3", "py", "node", "npm", "npx", "pytest", "git", "dotnet"}

    def _workspace(self, workspace_id: str) -> Path:
        workspace = next((root for root in self.allowed_roots if workspace_id == root.name), None)
        if workspace is None:
            raise PermissionError("Terminal workspace is not allowlisted")
        return workspace

    async def execute(self, input: dict[str, object]) -> dict[str, object]:
        if shutil.which("docker"):
            return await self._docker_execute(input)
        return await self._trusted_execute(input)

    async def _docker_execute(self, input: dict[str, object]) -> dict[str, object]:
        workspace = self._workspace(str(input["workspace_id"]))
        command = input["command"]
        if not isinstance(command, list) or not command:
            raise ValueError("Docker command must be a non-empty argument array")
        executable = str(command[0])
        if executable not in {"python", "python3", "node", "pytest", "git", "dotnet"}:
            raise PermissionError("Command executable is not allowlisted")
        arguments = ["docker", "run", "--rm", "--network=none", "--cpus=1", "--memory=512m", "-v", f"{workspace}:/{workspace.name}:rw", "-w", f"/{workspace.name}", "python:3.12-slim" if executable.startswith("python") else "node:22-slim", executable, *[str(argument) for argument in command[1:]]]
        process = await asyncio.create_subprocess_exec(*arguments, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
        try:
            stdout, stderr = await asyncio.wait_for(process.communicate(), timeout=self.timeout_seconds)
        except asyncio.TimeoutError:
            process.kill()
            await process.wait()
            raise TimeoutError("Docker execution timed out")
        return {"exit_code": process.returncode, "stdout": stdout.decode("utf-8", "replace")[:100_000], "stderr": stderr.decode("utf-8", "replace")[:100_000], "environment": "docker"}

    async def _trusted_execute(self, input: dict[str, object]) -> dict[str, object]:
        workspace = self._workspace(str(input["workspace_id"]))
        command = input["command"]
        if not isinstance(command, list) or not command:
            raise ValueError("Trusted command must be a non-empty argument array")
        executable = str(command[0])
        executable_name = Path(executable).stem.lower()
        if Path(executable).is_absolute():
            allowed_absolute = executable_name in {"python", "python3", "python312", "py", "node", "npm", "npx", "pytest", "git", "dotnet"}
            if not allowed_absolute:
                raise PermissionError("Command executable is not allowlisted")
            resolved = executable
        else:
            if executable not in {"python", "python3", "py", "node", "npm", "npx", "pytest", "git", "dotnet"}:
                raise PermissionError("Command executable is not allowlisted")
            resolved = shutil.which(executable)
        if resolved is None:
            raise TerminalExecutionError(f"Executable unavailable: {executable}")
        process = await asyncio.create_subprocess_exec(resolved, *[str(argument) for argument in command[1:]], cwd=workspace, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
        try:
            stdout, stderr = await asyncio.wait_for(process.communicate(), timeout=self.timeout_seconds)
        except asyncio.TimeoutError:
            process.kill()
            await process.wait()
            raise TimeoutError("Local trusted execution timed out")
        return {"exit_code": process.returncode, "stdout": stdout.decode("utf-8", "replace")[:100_000], "stderr": stderr.decode("utf-8", "replace")[:100_000], "environment": "host-trusted"}
