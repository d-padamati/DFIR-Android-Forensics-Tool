
"""Tests for upgraded timeline services."""

import pytest

from cybrot.application.services.timeline_service import (
    TimelineService,
)


class FakeAnalysisService:

    def list_artifacts(self, case_dir):

        return [
            {
                "event_time": "2026-01-02T10:00:00Z",
                "artifact_type": "message",
                "file_name": "synthetic.db",
                "title": "Sample B",
                "source_locator": "row:2",
            },
            {
                "event_time": "2026-01-01T10:00:00Z",
                "artifact_type": "call",
                "file_name": "synthetic.db",
                "title": "Sample A",
                "source_locator": "row:1",
            },
            {
                "event_time": "2026-01-03T10:00:00Z",
                "artifact_type": "message",
                "file_name": "synthetic.db",
                "title": "Sample C",
                "source_locator": "row:3",
            },
        ]


@pytest.fixture
def service():
    return TimelineService(
        analysis=FakeAnalysisService()
    )


def test_chronological_sort(service, tmp_path):

    result = service.query(tmp_path)

    assert len(result) == 3
    assert result[0]["title"] == "Sample A"
    assert result[-1]["title"] == "Sample C"


def test_artifact_filter(service, tmp_path):

    result = service.query(
        tmp_path,
        artifact_type="message",
    )

    assert len(result) == 2

    assert all(
        item["artifact_type"] == "message"
        for item in result
    )


def test_analytics(service, tmp_path):

    result = service.get_analytics(tmp_path)

    assert result["total_events"] == 3
    assert result["invalid_events"] == 0
    assert result["event_categories"]["message"] == 2
    assert result["event_categories"]["call"] == 1


def test_date_range(service, tmp_path):

    result = service.query_range(
        tmp_path,
        "2026-01-01T00:00:00Z",
        "2026-01-02T23:59:59Z",
    )

    assert len(result) == 2


def test_invalid_date_range(service, tmp_path):

    with pytest.raises(ValueError):

        service.query_range(
            tmp_path,
            "2026-01-03T00:00:00Z",
            "2026-01-01T00:00:00Z",
        )


def test_source_provenance(service, tmp_path):

    result = service.query(tmp_path)

    assert result[0]["source_locator"] == "row:1"
    assert result[0]["file_name"] == "synthetic.db"


def test_timezone_sort(tmp_path):

    class OffsetAnalysis:

        def list_artifacts(self, case_dir):
            return [
                {
                    "event_time": "2026-01-01T10:00:00Z",
                    "title": "Later",
                },
                {
                    "event_time": "2026-01-01T12:00:00+05:30",
                    "title": "Earlier",
                },
            ]

    service = TimelineService(OffsetAnalysis())
    result = service.query(tmp_path)

    assert result[0]["title"] == "Earlier"
    assert result[1]["title"] == "Later"


def test_invalid_timestamp(tmp_path):

    class InvalidAnalysis:

        def list_artifacts(self, case_dir):
            return [
                {"event_time": "invalid"},
                {"event_time": "2026-01-01T10:00:00Z"},
            ]

    service = TimelineService(InvalidAnalysis())

    result = service.query(tmp_path)
    analytics = service.get_analytics(tmp_path)

    assert len(result) == 2
    assert result[-1]["event_time"] == "invalid"
    assert analytics["total_events"] == 1
    assert analytics["invalid_events"] == 1
