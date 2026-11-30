"""Conservative, read-only parsers for common Android SQLite artifact stores.

Only recognized schemas are parsed. Unknown databases are left untouched and
reported as unsupported instead of being guessed at.
"""

from __future__ import annotations

import sys
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

# Add project root to Python path
PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from cybrot.case_store import (
    get_evidence,
    record_event,
    sha256_file,
    store_analysis_results,
)


PARSER_ID = "cybrot.android.sqlite"
PARSER_VERSION = "1.0.0"


def _quote(identifier: str) -> str:
    return '"' + identifier.replace('"', '""') + '"'


def _columns(conn: sqlite3.Connection, table: str) -> set[str]:
    return {row[1].lower() for row in conn.execute(f"PRAGMA table_info({_quote(table)})")}


def _field(row: sqlite3.Row, *names: str) -> Any:
    lowered = {key.lower(): key for key in row.keys()}
    for name in names:
        original = lowered.get(name.lower())
        if original is not None:
            return row[original]
    return None


def _text(value: Any) -> str:
    return "" if value is None else str(value)


def _safe_json(value: Any) -> Any:
    if isinstance(value, bytes):
        return {"binary_hex": value.hex()[:256], "total_bytes": len(value)}
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    return str(value)


def _epoch(value: Any) -> str | None:
    if value in (None, ""):
        return None
    try:
        number = float(value)
        if abs(number) > 100_000_000_000:
            number /= 1000
        return datetime.fromtimestamp(number, timezone.utc).isoformat(timespec="milliseconds")
    except (ValueError, TypeError, OSError, OverflowError):
        return None


def _chrome_time(value: Any) -> str | None:
    if value in (None, ""):
        return None
    try:
        micros = int(value)
        if micros <= 0:
            return None
        stamp = datetime(1601, 1, 1, tzinfo=timezone.utc) + timedelta(microseconds=micros)
        return stamp.isoformat(timespec="milliseconds")
    except (ValueError, TypeError, OverflowError):
        return None


def _parse_sms(conn: sqlite3.Connection, table: str, columns: set[str]) -> list[dict[str, Any]]:
    if not {"address", "body", "date"}.issubset(columns):
        return []
    records = []
    for row in conn.execute(f"SELECT rowid AS _cybrot_rowid, * FROM {_quote(table)}"):
        row_id = _field(row, "_id", "id", "_cybrot_rowid")
        direction = _field(row, "type")
        direction_label = {1: "received", 2: "sent", 3: "draft", 4: "outbox"}.get(
            int(direction) if str(direction).isdigit() else None, "unknown")
        records.append({
            "artifact_type": "message",
            "title": f"SMS {direction_label}: {_text(_field(row, 'address')) or '(no address)'}",
            "event_time": _epoch(_field(row, "date")),
            "source_locator": f"{table}.rowid={row_id}",
            "details": {
                "address": _text(_field(row, "address")), "body": _text(_field(row, "body")),
                "direction": direction_label, "type_code": direction,
                "thread_id": _field(row, "thread_id"), "date_sent": _epoch(_field(row, "date_sent")),
                "status": _field(row, "status"),
            },
        })
    return records


def _parse_calls(conn: sqlite3.Connection, table: str, columns: set[str]) -> list[dict[str, Any]]:
    if not {"number", "date"}.issubset(columns):
        return []
    records = []
    for row in conn.execute(f"SELECT rowid AS _cybrot_rowid, * FROM {_quote(table)}"):
        row_id = _field(row, "_id", "id", "_cybrot_rowid")
        call_type = _field(row, "type")
        records.append({
            "artifact_type": "call",
            "title": f"Call: {_text(_field(row, 'cached_name', 'name', 'number')) or '(unknown)'}",
            "event_time": _epoch(_field(row, "date")),
            "source_locator": f"{table}.rowid={row_id}",
            "details": {
                "number": _text(_field(row, "number")),
                "name": _text(_field(row, "cached_name", "name")),
                "type_code": call_type, "duration_seconds": _field(row, "duration"),
                "geocoded_location": _field(row, "geocoded_location"),
                "presentation": _field(row, "presentation"),
            },
        })
    return records


def _parse_chrome_urls(conn: sqlite3.Connection, columns: set[str]) -> list[dict[str, Any]]:
    if not {"url", "last_visit_time"}.issubset(columns):
        return []
    records = []
    for row in conn.execute('SELECT rowid AS _cybrot_rowid, * FROM "urls"'):
        row_id = _field(row, "id", "_cybrot_rowid")
        records.append({
            "artifact_type": "browser_visit",
            "title": _text(_field(row, "title")) or _text(_field(row, "url")),
            "event_time": _chrome_time(_field(row, "last_visit_time")),
            "source_locator": f"urls.rowid={row_id}",
            "details": {"url": _text(_field(row, "url")), "title": _text(_field(row, "title")),
                        "visit_count": _field(row, "visit_count"), "typed_count": _field(row, "typed_count")},
        })
    return records


def _parse_contacts(conn: sqlite3.Connection, tables: set[str]) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    if "data" in tables and "mimetypes" in tables:
        data_cols, mime_cols = _columns(conn, "data"), _columns(conn, "mimetypes")
        if {"data1", "mimetype_id"}.issubset(data_cols) and {"_id", "mimetype"}.issubset(mime_cols):
            name_col = "display_name" if "display_name" in data_cols else None
            query = ('SELECT d.rowid AS _cybrot_rowid, d.data1, d.raw_contact_id, '
                     'm.mimetype' + (', d.' + name_col if name_col else '') +
                     ' FROM "data" d JOIN "mimetypes" m ON d.mimetype_id=m._id')
            for row in conn.execute(query):
                mime = _text(_field(row, "mimetype"))
                if any(token in mime for token in ("/name", "/phone", "/email")):
                    value = _text(_field(row, "data1"))
                    if not value:
                        continue
                    records.append({
                        "artifact_type": "contact",
                        "title": _text(_field(row, "display_name")) or value,
                        "event_time": None,
                        "source_locator": f"data.rowid={_field(row, '_cybrot_rowid')}",
                        "details": {"value": value, "kind": mime,
                                    "raw_contact_id": _field(row, "raw_contact_id")},
                    })
    if not records and "contacts" in tables:
        columns = _columns(conn, "contacts")
        if "display_name" in columns or "name" in columns:
            for row in conn.execute('SELECT rowid AS _cybrot_rowid, * FROM "contacts"'):
                name = _text(_field(row, "display_name", "name"))
                records.append({
                    "artifact_type": "contact", "title": name or "Contact",
                    "event_time": None,
                    "source_locator": f"contacts.rowid={_field(row, '_id', 'id', '_cybrot_rowid')}",
                    "details": {key: _safe_json(row[key]) for key in row.keys() if not key.startswith("_cybrot")},
                })
    return records


def _parse_database(path: Path) -> list[dict[str, Any]]:
    uri = path.resolve().as_uri() + "?mode=ro"
    conn = sqlite3.connect(uri, uri=True)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA query_only=ON")
    try:
        tables = {row[0].lower() for row in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'")}
        records: list[dict[str, Any]] = []
        for name in ("sms", "mmssms"):
            if name in tables:
                records.extend(_parse_sms(conn, name, _columns(conn, name)))
        for name in ("call_log", "calls"):
            if name in tables:
                records.extend(_parse_calls(conn, name, _columns(conn, name)))
        if "urls" in tables:
            records.extend(_parse_chrome_urls(conn, _columns(conn, "urls")))
        records.extend(_parse_contacts(conn, tables))
        return records
    finally:
        conn.close()


def analyze_evidence(case_dir: Path, evidence_id: str, actor: str) -> dict[str, Any]:
    evidence = get_evidence(case_dir, evidence_id)
    if not evidence:
        raise KeyError(f"Evidence item not found: {evidence_id}")
    path = Path(evidence["source_path"])
    if not path.is_file():
        raise FileNotFoundError(f"Evidence source is unavailable: {path}")
    if not evidence.get("sha256") or evidence.get("hash_status") != "complete":
        raise ValueError("Analysis requires a completed import hash baseline.")
    before_hash = sha256_file(path)
    if before_hash != evidence["sha256"]:
        record_event(case_dir, actor, "analysis_blocked_hash_mismatch", {
            "evidence_id": evidence_id, "expected_sha256": evidence["sha256"],
            "observed_sha256": before_hash,
        })
        raise ValueError("The source file no longer matches its import hash. Verify the evidence before analysis.")
    record_event(case_dir, actor, "analysis_started", {
        "evidence_id": evidence_id, "parser_id": PARSER_ID, "parser_version": PARSER_VERSION,
    })
    records = _parse_database(path)
    after_hash = sha256_file(path)
    if after_hash != evidence["sha256"]:
        record_event(case_dir, actor, "analysis_blocked_changed_source", {
            "evidence_id": evidence_id, "expected_sha256": evidence["sha256"],
            "observed_sha256": after_hash,
        })
        raise ValueError("The source changed during analysis; no results were saved.")
    if not records:
        raise ValueError("No supported SMS, call log, contacts, or Chrome history schema was found in this database.")
    store_analysis_results(case_dir, evidence_id, parser_id=PARSER_ID,
                           parser_version=PARSER_VERSION, records=records, actor=actor)
    return {"record_count": len(records), "parser_id": PARSER_ID, "parser_version": PARSER_VERSION}
