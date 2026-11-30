"""Case-management use cases, independent of Tkinter."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

from cybrot import case_store


@dataclass(frozen=True)
class CreateCaseRequest:
    """Validated input values collected by a presentation client."""

    case_dir: Path
    case_id: str
    name: str
    examiner: str
    organization: str = ""
    notes: str = ""


class CaseRepository(Protocol):
    """Persistence operations required by CaseService."""

    def create_case(self, case_dir: Path, *, case_id: str, name: str,
                    examiner: str, organization: str = "", notes: str = "") -> dict[str, Any]: ...

    def open_case(self, case_dir: Path) -> dict[str, Any]: ...


class _CaseStoreRepository:
    """Adapter preserving the existing case_store implementation."""

    create_case = staticmethod(case_store.create_case)
    open_case = staticmethod(case_store.open_case)


class CaseService:
    """Create and reopen cases through an injectable persistence boundary."""

    def __init__(self, repository: CaseRepository | None = None) -> None:
        self._repository = repository or _CaseStoreRepository()

    def create_case(self, request: CreateCaseRequest) -> dict[str, Any]:
        return self._repository.create_case(
            request.case_dir,
            case_id=request.case_id,
            name=request.name,
            examiner=request.examiner,
            organization=request.organization,
            notes=request.notes,
        )

    def open_case(self, case_dir: Path) -> dict[str, Any]:
        return self._repository.open_case(case_dir)

