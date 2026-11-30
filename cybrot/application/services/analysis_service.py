"""Analysis orchestration around the existing read-only Android parser."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

from cybrot import android_parser, case_store


class AnalysisRepository(Protocol):
    def list_artifacts(self, case_dir: Path, *, limit: int = 5000) -> list[dict[str, Any]]: ...


class _CaseStoreAnalysisRepository:
    list_artifacts = staticmethod(case_store.list_artifacts)


@dataclass(frozen=True)
class ParserInfo:
    parser_id: str
    version: str
    input_format: str
    artifact_types: tuple[str, ...]


class ParserService:
    """Registry and invocation boundary for available artifact parsers."""

    def list_parsers(self) -> tuple[ParserInfo, ...]:
        return (ParserInfo(
            parser_id=android_parser.PARSER_ID,
            version=android_parser.PARSER_VERSION,
            input_format="SQLite database",
            artifact_types=("message", "call", "contact", "browser_visit"),
        ),)

    def analyze(self, case_dir: Path, evidence_id: str, actor: str,
                parser_id: str | None = None) -> dict[str, Any]:
        if parser_id and parser_id != android_parser.PARSER_ID:
            raise ValueError(f"Unsupported parser ID: {parser_id}")
        return android_parser.analyze_evidence(case_dir, evidence_id, actor)


class AnalysisService:
    """Run supported analysis and retrieve its source-linked artifacts."""

    def __init__(self, repository: AnalysisRepository | None = None,
                 parser_service: ParserService | None = None) -> None:
        self._repository = repository or _CaseStoreAnalysisRepository()
        self._parser_service = parser_service or ParserService()

    def list_parsers(self) -> tuple[ParserInfo, ...]:
        return self._parser_service.list_parsers()

    def analyze(self, case_dir: Path, evidence_id: str, actor: str,
                parser_id: str | None = None) -> dict[str, Any]:
        return self._parser_service.analyze(case_dir, evidence_id, actor, parser_id)

    def list_artifacts(self, case_dir: Path, *, limit: int = 5000) -> list[dict[str, Any]]:
        return self._repository.list_artifacts(case_dir, limit=limit)

