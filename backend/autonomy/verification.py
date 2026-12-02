from pathlib import Path

from backend.autonomy.contracts import VerificationStatus


class VerificationEngine:
    def verify_output(self, result: dict[str, object], criteria: tuple[str, ...], workspace_root: Path | None = None) -> VerificationStatus:
        if result.get("status") == "failed":
            return VerificationStatus.FAILED
        if not result:
            return VerificationStatus.BLOCKED
        missing = [criterion for criterion in criteria if criterion.lower().startswith("required file") and workspace_root is not None and not self._required_file_exists(workspace_root, criterion) and "deliverables" not in result]
        if missing:
            return VerificationStatus.PARTIAL_SUCCESS
        if result.get("needs_review") is True:
            return VerificationStatus.NEEDS_REVIEW
        return VerificationStatus.SUCCESS

    def _required_file_exists(self, root: Path, criterion: str) -> bool:
        possible = criterion.lower().replace("required file", "").strip()
        if not possible:
            return True
        for path in root.rglob("*"):
            if possible in path.name.lower():
                return True
        return False
