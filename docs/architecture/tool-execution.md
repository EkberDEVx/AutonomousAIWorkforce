# Tool Execution Engine

Tool execution is centralized in `ToolRegistry` and `ToolPipeline`. Every invocation is permission-checked, receives a typed task/agent origin, is audited in SQLite, and is returned as a typed result with duration and redacted input/output.

Filesystem access is restricted to configured workspace roots and rejects traversal. Atomic writes use temporary files and `os.replace`. Delete operations require explicit HIGH-risk delete permission.

Git operations use argument arrays and workspace allowlists. Push and force operations are not implemented. Commit is a local operation only.

Terminal execution prefers Docker with `--network=none`, CPU/memory limits, workspace mount, timeout, and 100KB output limits. Docker absence falls back only to allowlisted trusted commands on the local host. Arbitrary agent shell strings are not executed.

Browser navigation is domain allowlisted and does not implement unrestricted Playwright interaction in this phase. Full Playwright sessions, screenshots, form interaction, and downloads remain a follow-up capability.

DOCX, XLSX, and PDF tools are registered as declared capabilities but not executable until their document libraries are added and tested. Markdown, JSON, and CSV are real local artifact generators.
