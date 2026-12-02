import tempfile
from pathlib import Path

import pytest

from backend.tools.filesystem import FilesystemToolkit
from backend.tools.security import WorkspaceSecurity


@pytest.fixture
def toolkit():
    with tempfile.TemporaryDirectory() as directory:
        yield FilesystemToolkit(WorkspaceSecurity([directory], max_file_bytes=1024)), Path(directory), Path(directory).name


def test_read_write_edit_and_search(toolkit) -> None:
    filesystem, root, workspace_id = toolkit
    assert filesystem.write_file(workspace_id, "note.txt", "hello", overwrite=False)["size"] == 5
    assert filesystem.edit_file(workspace_id, "note.txt", "hello", "world")["size"] == 5
    assert filesystem.read_file(workspace_id, "note.txt")["content"] == "world"
    assert filesystem.search_files(workspace_id, "*.txt", "world")["matches"]


def test_safe_overwrite_and_traversal(toolkit) -> None:
    filesystem, root, workspace_id = toolkit
    filesystem.write_file(workspace_id, "note.txt", "one")
    with pytest.raises(FileExistsError):
        filesystem.write_file(workspace_id, "note.txt", "two")
    with pytest.raises(PermissionError):
        filesystem.read_file(workspace_id, "../outside.txt")
