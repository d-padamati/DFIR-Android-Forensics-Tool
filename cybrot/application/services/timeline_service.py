
"""Normalized, source-linked timeline queries and analytics."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from cybrot.application.services.analysis_service import (
    AnalysisService,
)

from cybrot.application.services.timeline_analytics import (
    TimelineAnalytics,
)


class TimelineService:

    def __init__(
        self,
        analysis: AnalysisService | None = None,
    ) -> None:

        self._analysis = (
            analysis if analysis is not None
            else AnalysisService()
        )

        self._analytics = TimelineAnalytics()

    @staticmethod
    def _normalize_timestamp(value):

        if isinstance(value, bool):
            raise ValueError("Invalid timestamp.")

        return TimelineAnalytics.normalize_timestamp(value)

    def query(
        self,
        case_dir: Path,
        artifact_type: str | None = None,
    ) -> list[dict[str, Any]]:

        valid = []
        invalid = []

        for item in self._analysis.list_artifacts(case_dir):

            timestamp = item.get("event_time")

            if timestamp is None or timestamp == "":
                continue

            if (
                artifact_type is not None
                and item.get("artifact_type") != artifact_type
            ):
                continue

            try:
                normalized = self._normalize_timestamp(
                    timestamp
                )

                valid.append((normalized, item))

            except (
                ValueError,
                TypeError,
                OverflowError,
                OSError,
            ):
                invalid.append(item)

        valid.sort(key=lambda pair: pair[0])

        # Preserve invalid records for examination,
        # but place them after valid chronological events.
        return [item for _, item in valid] + invalid

    def get_analytics(
        self,
        case_dir: Path,
        artifact_type: str | None = None,
    ) -> dict:

        records = self.query(
            case_dir,
            artifact_type,
        )

        events = [
            {
                "timestamp": (
                    None
                    if isinstance(
                        item.get("event_time"), bool
                    )
                    else item.get("event_time")
                ),
                "category": item.get("artifact_type"),
                "source": item.get("file_name"),
            }
            for item in records
        ]

        return self._analytics.analyze(events)

    def query_range(
        self,
        case_dir: Path,
        start,
        end,
        artifact_type: str | None = None,
    ) -> list[dict[str, Any]]:

        start_time = self._normalize_timestamp(start)
        end_time = self._normalize_timestamp(end)

        if start_time > end_time:
            raise ValueError("Invalid timeline date range.")

        filtered = []

        for item in self.query(
            case_dir,
            artifact_type,
        ):

            try:
                timestamp = self._normalize_timestamp(
                    item["event_time"]
                )

            except (
                KeyError,
                ValueError,
                TypeError,
                OverflowError,
                OSError,
            ):
                continue

            if start_time <= timestamp <= end_time:
                filtered.append(item)

        return filtered
