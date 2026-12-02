from pathlib import Path

from backend.database.tool_repository import ToolRepository
from backend.tools.browser import BrowserAdapter
from backend.tools.documents import DocumentToolkit
from backend.tools.filesystem import FilesystemToolkit
from backend.tools.git_tools import GitToolkit
from backend.tools.pipeline import ToolPipeline
from backend.tools.registry import default_tool_registry
from backend.tools.security import WorkspaceSecurity
from backend.tools.terminal import TerminalToolkit


class ToolService:
    def __init__(self, database_path: str = "autonomous_ai_workforce.db") -> None:
        workspace_root = Path.cwd()
        workspace_id = workspace_root.name
        self.registry = default_tool_registry()
        self.repository = ToolRepository(database_path)
        security = WorkspaceSecurity([str(workspace_root)])
        filesystem = FilesystemToolkit(security)
        git = GitToolkit([str(workspace_root)])
        terminal = TerminalToolkit([str(workspace_root)])
        browser = BrowserAdapter(["example.com", "wikipedia.org"])
        documents = DocumentToolkit(workspace_root)

        async def fs_read(input: dict[str, object]) -> dict[str, object]:
            return filesystem.read_file(str(input.get("workspace_id", workspace_id)), str(input["path"]))

        async def fs_write(input: dict[str, object]) -> dict[str, object]:
            return filesystem.write_file(str(input.get("workspace_id", workspace_id)), str(input["path"]), str(input["content"]), bool(input.get("overwrite", False)))

        async def fs_edit(input: dict[str, object]) -> dict[str, object]:
            return filesystem.edit_file(str(input.get("workspace_id", workspace_id)), str(input["path"]), str(input["old_text"]), str(input["new_text"]))

        async def fs_create_directory(input: dict[str, object]) -> dict[str, object]:
            return filesystem.create_directory(str(input.get("workspace_id", workspace_id)), str(input["path"]))

        async def fs_list(input: dict[str, object]) -> dict[str, object]:
            return filesystem.list_directory(str(input.get("workspace_id", workspace_id)), str(input.get("path", ".")))

        async def fs_search(input: dict[str, object]) -> dict[str, object]:
            return filesystem.search_files(str(input.get("workspace_id", workspace_id)), str(input["pattern"]), input.get("text") if isinstance(input.get("text"), str) else None)

        async def fs_move(input: dict[str, object]) -> dict[str, object]:
            return filesystem.move_file(str(input.get("workspace_id", workspace_id)), str(input["source"]), str(input["destination"]))

        async def fs_copy(input: dict[str, object]) -> dict[str, object]:
            return filesystem.copy_file(str(input.get("workspace_id", workspace_id)), str(input["source"]), str(input["destination"]))

        async def fs_metadata(input: dict[str, object]) -> dict[str, object]:
            return filesystem.file_metadata(str(input.get("workspace_id", workspace_id)), str(input["path"]))

        async def fs_delete(input: dict[str, object]) -> dict[str, object]:
            return filesystem.delete_file(str(input.get("workspace_id", workspace_id)), str(input["path"]))

        executors: dict[str, object] = {
            "read_file": fs_read,
            "write_file": fs_write,
            "edit_file": fs_edit,
            "create_directory": fs_create_directory,
            "list_directory": fs_list,
            "search_files": fs_search,
            "move_file": fs_move,
            "copy_file": fs_copy,
            "file_metadata": fs_metadata,
            "delete_file": fs_delete,
            "git_status": git.status,
            "git_diff": git.diff,
            "git_log": git.log,
            "git_branch": git.branch,
            "git_create_branch": git.create_branch,
            "git_add": git.add,
            "git_commit": git.commit,
            "git_checkout": git.checkout,
            "terminal_execute": terminal.execute,
            "python_execute": terminal.execute,
            "browser_navigate": browser.navigate,
            "generate_markdown": documents.markdown,
            "generate_json": documents.json_artifact,
            "generate_csv": documents.csv_artifact,
        }
        self.pipeline = ToolPipeline(self.registry, self.repository, executors=executors)
