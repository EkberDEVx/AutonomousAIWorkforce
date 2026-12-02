from backend.tools.contracts import Permission, RiskLevel, ToolDefinition


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, ToolDefinition] = {}

    def register(self, tool: ToolDefinition) -> None:
        if tool.id in self._tools:
            raise ValueError(f"Tool already registered: {tool.id}")
        self._tools[tool.id] = tool

    def get(self, tool_id: str) -> ToolDefinition:
        if tool_id not in self._tools:
            raise KeyError(f"Unknown tool: {tool_id}")
        return self._tools[tool_id]

    def discover(self) -> list[ToolDefinition]:
        return sorted(self._tools.values(), key=lambda tool: tool.id)


def default_tool_registry() -> ToolRegistry:
    registry = ToolRegistry()
    base = {
        "read_file": ("read_file", "Read a UTF-8 file in an approved workspace", (Permission.FILE_READ,), RiskLevel.LOW, "host-trusted"),
        "write_file": ("write_file", "Create or atomically update a UTF-8 file", (Permission.FILE_WRITE,), RiskLevel.MEDIUM, "host-trusted"),
        "edit_file": ("edit_file", "Replace exact text in an approved file", (Permission.FILE_WRITE,), RiskLevel.MEDIUM, "host-trusted"),
        "create_directory": ("create_directory", "Create an approved workspace directory", (Permission.FILE_WRITE,), RiskLevel.MEDIUM, "host-trusted"),
        "list_directory": ("list_directory", "List files in an approved workspace directory", (Permission.FILE_READ,), RiskLevel.LOW, "host-trusted"),
        "search_files": ("search_files", "Search approved workspace file names and text", (Permission.FILE_READ,), RiskLevel.LOW, "host-trusted"),
        "move_file": ("move_file", "Move an approved workspace file", (Permission.FILE_WRITE,), RiskLevel.MEDIUM, "host-trusted"),
        "copy_file": ("copy_file", "Copy an approved workspace file", (Permission.FILE_WRITE,), RiskLevel.MEDIUM, "host-trusted"),
        "file_metadata": ("file_metadata", "Inspect approved workspace file metadata", (Permission.FILE_READ,), RiskLevel.LOW, "host-trusted"),
        "delete_file": ("delete_file", "Delete an approved workspace file", (Permission.FILE_DELETE,), RiskLevel.HIGH, "host-trusted"),
        "terminal_execute": ("terminal_execute", "Execute an allowlisted shell command", (Permission.TERMINAL_EXECUTE,), RiskLevel.MEDIUM, "docker"),
        "python_execute": ("python_execute", "Execute Python in an isolated environment", (Permission.TERMINAL_EXECUTE,), RiskLevel.MEDIUM, "docker"),
        "git_status": ("git_status", "Inspect repository status", (Permission.GIT_READ,), RiskLevel.LOW, "host-trusted"),
        "git_diff": ("git_diff", "Inspect repository diff", (Permission.GIT_READ,), RiskLevel.LOW, "host-trusted"),
        "git_log": ("git_log", "Inspect repository history", (Permission.GIT_READ,), RiskLevel.LOW, "host-trusted"),
        "git_branch": ("git_branch", "List branches", (Permission.GIT_READ,), RiskLevel.LOW, "host-trusted"),
        "git_create_branch": ("git_create_branch", "Create a local branch", (Permission.GIT_WRITE,), RiskLevel.MEDIUM, "host-trusted"),
        "git_add": ("git_add", "Stage repository files", (Permission.GIT_WRITE,), RiskLevel.MEDIUM, "host-trusted"),
        "git_commit": ("git_commit", "Create a local commit", (Permission.GIT_WRITE,), RiskLevel.HIGH, "host-trusted"),
        "git_checkout": ("git_checkout", "Checkout a local branch", (Permission.GIT_WRITE,), RiskLevel.MEDIUM, "host-trusted"),
        "browser_navigate": ("browser_navigate", "Navigate an allowlisted website", (Permission.BROWSER_NAVIGATE,), RiskLevel.MEDIUM, "browser"),
        "generate_markdown": ("generate_markdown", "Generate a Markdown artifact", (Permission.DOCUMENT_WRITE,), RiskLevel.MEDIUM, "host-trusted"),
        "generate_json": ("generate_json", "Generate or process JSON data", (Permission.DOCUMENT_WRITE,), RiskLevel.MEDIUM, "host-trusted"),
        "generate_csv": ("generate_csv", "Generate a CSV artifact", (Permission.DOCUMENT_WRITE,), RiskLevel.MEDIUM, "host-trusted"),
        "generate_docx": ("generate_docx", "Generate a DOCX artifact", (Permission.DOCUMENT_WRITE,), RiskLevel.MEDIUM, "host-trusted"),
        "generate_xlsx": ("generate_xlsx", "Generate an XLSX artifact", (Permission.DOCUMENT_WRITE,), RiskLevel.MEDIUM, "host-trusted"),
        "generate_pdf": ("generate_pdf", "Generate a PDF artifact", (Permission.DOCUMENT_WRITE,), RiskLevel.MEDIUM, "host-trusted"),
    }
    for tool_id, (name, description, permissions, risk, environment) in base.items():
        registry.register(ToolDefinition(id=tool_id, name=name, description=description, input_schema={"type": "object"}, output_schema={"type": "object"}, required_permissions=permissions, environment=environment, risk_level=risk))
    return registry
