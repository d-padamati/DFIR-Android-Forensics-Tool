
import hashlib
import sqlite3

import pytest

from cybrot.application.services.sqlite_view_service import (
    SQLiteViewService,
)

from cybrot.application.services.timeline_analytics import (
    TimelineAnalytics,
)


@pytest.fixture
def database(tmp_path):

    path = tmp_path / "synthetic.db"

    connection = sqlite3.connect(path)

    try:
        connection.execute(
            "CREATE TABLE samples ("
            "id INTEGER PRIMARY KEY, "
            "label TEXT, "
            "payload BLOB)"
        )

        connection.executemany(
            "INSERT INTO samples VALUES (?, ?, ?)",
            [
                (1, "Sample A", b"abc"),
                (2, "Sample B", b"def"),
            ],
        )

        connection.commit()

    finally:
        connection.close()

    return path


def test_database_statistics(database):

    service = SQLiteViewService()
    result = service.get_database_statistics(database)

    assert result["table_count"] == 1
    assert result["page_size"] > 0
    assert "samples" in result["tables"]


def test_database_integrity(database):

    service = SQLiteViewService()

    result = service.check_integrity(database)

    assert result["passed"] is True


def test_table_statistics(database):

    result = SQLiteViewService().get_table_statistics(
        database,
        "samples",
    )

    assert result["row_count"] == 2
    assert result["column_count"] == 3


def test_table_schema(database):

    result = SQLiteViewService().get_schema(
        database,
        "samples",
    )

    assert result[0]["name"] == "id"
    assert result[0]["primary_key"] == 1


def test_binary_data_is_masked(database):

    columns, rows = SQLiteViewService().preview_table(
        database,
        "samples",
    )

    assert columns == ["id", "label", "payload"]
    assert rows[0][2] == "[binary data]"


def test_invalid_preview_limit(database):

    with pytest.raises(ValueError):

        SQLiteViewService().preview_table(
            database,
            "samples",
            limit=-1,
        )


def test_source_remains_unchanged(database):

    before = hashlib.sha256(
        database.read_bytes()
    ).hexdigest()

    service = SQLiteViewService()

    service.list_tables(database)
    service.check_integrity(database)
    service.get_database_statistics(database)
    service.get_schema(database, "samples")
    service.preview_table(database, "samples")

    after = hashlib.sha256(
        database.read_bytes()
    ).hexdigest()

    assert before == after


def test_timeline_field_mapping():

    records = [
        {
            "event_time": "2026-01-01T10:00:00Z",
            "artifact_type": "message",
            "file_name": "synthetic.db",
        }
    ]

    events = [
        {
            "timestamp": item["event_time"],
            "category": item["artifact_type"],
            "source": item["file_name"],
        }
        for item in records
    ]

    result = TimelineAnalytics().analyze(events)

    assert result["total_events"] == 1
    assert result["invalid_events"] == 0
    assert result["event_categories"]["message"] == 1


def test_timeline_date_filter():

    events = [
        {"timestamp": "2026-01-01T10:00:00Z"},
        {"timestamp": "2026-01-02T10:00:00Z"},
    ]

    result = TimelineAnalytics().filter_events(
        events,
        "2026-01-01T00:00:00Z",
        "2026-01-01T23:59:59Z",
    )

    assert len(result) == 1
