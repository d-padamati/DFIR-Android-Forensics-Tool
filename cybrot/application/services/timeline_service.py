"""Normalized, source-linked timeline queries."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from cybrot.application.services.analysis_service import AnalysisService


class TimelineService:
    def __init__(self, analysis: AnalysisService | None = None) -> None:
        self._analysis = analysis or AnalysisService()

    def query(self, case_dir: Path, artifact_type: str | None = None) -> list[dict[str, Any]]:
        records = [item for item in self._analysis.list_artifacts(case_dir)
                   if item.get("event_time") and
                   (artifact_type is None or item["artifact_type"] == artifact_type)]
        return sorted(records, key=lambda item: item["event_time"])

