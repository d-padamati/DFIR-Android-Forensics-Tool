"""Evidence catalog use cases, independent of Tkinter."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Protocol, Sequence

from cybrot import case_store


class EvidenceRepository(Protocol):
    """Persistence operations required by EvidenceService."""

    def import_evidence(self, case_dir: Path, paths: list[Path], examiner: str) -> list[dict[str, Any]]: ...

    def list_evidence(self, case_dir: Path) -> list[dict[str, Any]]: ...


class _CaseStoreEvidenceRepository:
    """Adapter preserving the current reference-based evidence store."""

    import_evidence = staticmethod(case_store.import_evidence)
    list_evidence = staticmethod(case_store.list_evidence)


class EvidenceService:
    """Catalog and enumerate evidence without modifying source files."""

    def __init__(self, repository: EvidenceRepository | None = None) -> None:
        self._repository = repository or _CaseStoreEvidenceRepository()

    def import_files(self, case_dir: Path, paths: Sequence[Path], actor: str) -> list[dict[str, Any]]:
        return self._repository.import_evidence(case_dir, list(paths), actor)

    def import_directory(self, case_dir: Path, source_directory: Path, actor: str) -> list[dict[str, Any]]:
        """Catalog regular files below a directory, excluding the case itself."""
        case_dir = case_dir.expanduser().resolve()
        source_directory = source_directory.expanduser().resolve(strict=True)
        if not source_directory.is_dir():
            raise ValueError("Choose a directory containing evidence files.")

        files: list[Path] = []
        for path in source_directory.rglob("*"):
            if path.is_symlink() or not path.is_file():
                continue
            resolved = path.resolve()
            try:
                resolved.relative_to(case_dir)
                continue
            except ValueError:
                files.append(resolved)

        if not files:
            raise ValueError("No regular evidence files were found in that folder.")
        return self.import_files(case_dir, files, actor)

    def list_evidence(self, case_dir: Path) -> list[dict[str, Any]]:
        return self._repository.list_evidence(case_dir)

