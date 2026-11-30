"""Evidence integrity verification use cases."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Protocol

from cybrot import case_store


class IntegrityRepository(Protocol):
    def verify_evidence(self, case_dir: Path, evidence_id: str, actor: str) -> dict[str, Any]: ...


class _CaseStoreIntegrityRepository:
    verify_evidence = staticmethod(case_store.verify_evidence)


class IntegrityService:
    def __init__(self, repository: IntegrityRepository | None = None) -> None:
        self._repository = repository or _CaseStoreIntegrityRepository()

    def verify(self, case_dir: Path, evidence_id: str, actor: str) -> dict[str, Any]:
        return self._repository.verify_evidence(case_dir, evidence_id, actor)

