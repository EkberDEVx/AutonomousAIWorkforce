import csv
import json
from pathlib import Path


class DocumentToolkit:
    def __init__(self, allowed_root: Path) -> None:
        self.allowed_root = allowed_root.resolve()

    def _target(self, workspace_id: str, file_name: str) -> Path:
        root = (self.allowed_root / workspace_id).resolve()
        target = (root / file_name).resolve()
        if root not in target.parents:
            raise PermissionError("Artifact path traversal blocked")
        root.mkdir(parents=True, exist_ok=True)
        return target

    async def markdown(self, input: dict[str, object]) -> dict[str, object]:
        target = self._target(str(input["workspace_id"]), str(input["file_name"]))
        target.write_text(str(input["content"]), encoding="utf-8")
        return {"path": str(target), "size": target.stat().st_size, "format": "markdown"}

    async def json_artifact(self, input: dict[str, object]) -> dict[str, object]:
        target = self._target(str(input["workspace_id"]), str(input["file_name"]))
        target.write_text(json.dumps(input["data"], indent=2, ensure_ascii=False), encoding="utf-8")
        return {"path": str(target), "size": target.stat().st_size, "format": "json"}

    async def csv_artifact(self, input: dict[str, object]) -> dict[str, object]:
        target = self._target(str(input["workspace_id"]), str(input["file_name"]))
        rows = input["rows"]
        if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
            raise ValueError("CSV rows must be objects")
        fieldnames = list(rows[0].keys()) if rows else [str(field) for field in input.get("columns", [])]
        with target.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)
        return {"path": str(target), "size": target.stat().st_size, "format": "csv", "rows": len(rows)}
