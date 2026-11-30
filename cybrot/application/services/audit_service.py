"""Case activity and audit operations for presentation clients."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Protocol

from cybrot import case_store


class AuditRepository(Protocol):
    def list_audit_events(self, case_dir: Path, limit: int = 200) -> list[dict[str, Any]]: ...

    def record_event(self, case_dir: Path, actor: str, action: str,
                     details: dict[str, Any]) -> None: ...


class _CaseStoreAuditRepository:
    list_audit_events = staticmethod(case_store.list_audit_events)
    record_event = staticmethod(case_store.record_event)


class AuditService:
    def __init__(self, repository: AuditRepository | None = None) -> None:
        self._repository = repository or _CaseStoreAuditRepository()

    def list_events(self, case_dir: Path, limit: int = 200) -> list[dict[str, Any]]:
        return self._repository.list_audit_events(case_dir, limit)

    def record_event(self, case_dir: Path, actor: str, action: str,
                     details: dict[str, Any]) -> None:
        self._repository.record_event(case_dir, actor, action, details)

