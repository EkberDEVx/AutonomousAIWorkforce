import asyncio
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

from backend.tools.documents import DocumentToolkit
from backend.tools.filesystem import FilesystemToolkit
from backend.tools.security import WorkspaceSecurity
from backend.tools.terminal import TerminalToolkit


@pytest.mark.asyncio
async def test_deterministic_fibonacci_workflow() -> None:
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        workspace_id = root.name
        filesystem = FilesystemToolkit(WorkspaceSecurity([directory], max_file_bytes=1024 * 1024))

        filesystem.create_directory(workspace_id, "src")
        filesystem.create_directory(workspace_id, "tests")
        filesystem.write_file(workspace_id, "src/fibonacci.py", "def fibonacci(n: int) -> int:\n    if n < 0:\n        raise ValueError('n must be non-negative')\n    if n < 2:\n        return n\n    a, b = 0, 1\n    for _ in range(2, n + 1):\n        a, b = b, a + b\n    return b\n", overwrite=False)
        filesystem.write_file(workspace_id, "tests/test_fibonacci.py", "from src.fibonacci import fibonacci\n\ndef test_base_cases():\n    assert fibonacci(0) == 0\n    assert fibonacci(1) == 1\n\ndef test_sequence():\n    assert fibonacci(10) == 55\n", overwrite=False)
        documents = DocumentToolkit(root)
        readme = await documents.markdown({"workspace_id": workspace_id, "file_name": "README.md", "content": "# Fibonacci Project\n\nRun `pytest`.\n"})

        result = await TerminalToolkit([directory], timeout_seconds=30).execute({
            "workspace_id": workspace_id,
            "command": [sys.executable, "-m", "pytest", "-q"],
        })

        assert result["exit_code"] == 0
        assert Path(root / "src/fibonacci.py").exists()
        assert Path(root / "tests/test_fibonacci.py").exists()
        assert "Fibonacci Project" in Path(str(readme["path"])).read_text(encoding="utf-8")
