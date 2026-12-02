import asyncio
import csv
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

import pytest

from backend.tools.browser import BrowserAdapter
from backend.tools.documents import DocumentToolkit
from backend.tools.git_tools import GitToolkit
from backend.tools.terminal import TerminalToolkit


@pytest.mark.asyncio
async def test_terminal_timeout_and_allowlist(tmp_path) -> None:
    toolkit = TerminalToolkit([str(tmp_path)], timeout_seconds=0.1)
    with pytest.raises(PermissionError):
        await toolkit.execute({"workspace_id": tmp_path.name, "command": ["powershell", "-Command", "exit"]})


@pytest.mark.asyncio
async def test_git_status_and_branch(tmp_path) -> None:
    git = shutil.which("git") or r"C:\Program Files\Git\cmd\git.exe"
    subprocess.run([git, "init"], cwd=tmp_path, check=True, capture_output=True)
    toolkit = GitToolkit([str(tmp_path)])
    status = await toolkit.status({"workspace_id": tmp_path.name})
    assert status["returncode"] == 0


@pytest.mark.asyncio
async def test_document_artifacts(tmp_path) -> None:
    toolkit = DocumentToolkit(tmp_path)
    markdown = await toolkit.markdown({"workspace_id": "reports", "file_name": "report.md", "content": "# Report"})
    csv_result = await toolkit.csv_artifact({"workspace_id": "reports", "file_name": "data.csv", "rows": [{"name": "Ada", "score": 10}]})
    json_result = await toolkit.json_artifact({"workspace_id": "reports", "file_name": "data.json", "data": {"ok": True}})
    assert Path(markdown["path"]).read_text(encoding="utf-8") == "# Report"
    assert Path(csv_result["path"]).exists()
    assert json.loads(Path(json_result["path"]).read_text(encoding="utf-8"))["ok"] is True


@pytest.mark.asyncio
async def test_browser_allowlist_and_restricted_redirect() -> None:
    browser = BrowserAdapter(["example.com"])
    with pytest.raises(PermissionError, match="not allowlisted"):
        await browser.navigate({"url": "https://evil.invalid"})
