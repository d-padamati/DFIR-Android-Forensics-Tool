"""Service tests for analysis, integrity, audit, timeline, and SQLite review."""

import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from cybrot.application.services import (
    AnalysisService,
    AuditService,
    CaseService,
    CreateCaseRequest,
    EvidenceService,
    IntegrityService,
    SQLiteViewService,
    TimelineService,
)


class AnalysisServiceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[1])
        self.root = Path(self.temp.name)
        self.case_dir = self.root / "case"
        self.case_service = CaseService()
        self.evidence_service = EvidenceService()
        self.analysis_service = AnalysisService()
        self.audit_service = AuditService()
        self.integrity_service = IntegrityService()
        self.sqlite_service = SQLiteViewService()
        self.timeline_service = TimelineService(self.analysis_service)
        self.case_service.create_case(CreateCaseRequest(
            case_dir=self.case_dir, case_id="ANALYSIS-001", name="Synthetic", examiner="Tester"))

    def tearDown(self):
        self.temp.cleanup()

    def test_analysis_and_timeline_services_return_traceable_events(self):
        database = self.root / "sms.sqlite"
        with closing(sqlite3.connect(database)) as connection, connection:
            connection.execute(
                "CREATE TABLE sms (_id INTEGER PRIMARY KEY, address TEXT, body TEXT, date INTEGER, type INTEGER)")
            connection.execute("INSERT INTO sms VALUES (1, 'synthetic-number', 'synthetic body', 1700000000000, 1)")
        evidence = self.evidence_service.import_files(self.case_dir, [database], "Tester")[0]

        result = self.analysis_service.analyze(self.case_dir, evidence["evidence_id"], "Tester")
        events = self.timeline_service.query(self.case_dir, "message")

        parsers = self.analysis_service.list_parsers()
        self.assertEqual(result["record_count"], 1)
        self.assertEqual(parsers[0].parser_id, result["parser_id"])
        self.assertIn("message", parsers[0].artifact_types)
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["evidence_id"], evidence["evidence_id"])
        self.assertIn("rowid=1", events[0]["source_locator"])
        with self.assertRaisesRegex(ValueError, "Unsupported parser ID"):
            self.analysis_service.analyze(
                self.case_dir, evidence["evidence_id"], "Tester", parser_id="unknown.parser")

    def test_integrity_service_verifies_imported_source(self):
        source = self.root / "evidence.bin"
        source.write_bytes(b"synthetic integrity fixture")
        evidence = self.evidence_service.import_files(self.case_dir, [source], "Tester")[0]

        result = self.integrity_service.verify(self.case_dir, evidence["evidence_id"], "Tester")

        self.assertEqual(result["status"], "match")
        self.assertEqual(source.read_bytes(), b"synthetic integrity fixture")

    def test_sqlite_view_and_audit_services_are_read_only_and_recorded(self):
        database = self.root / "view.sqlite"
        with closing(sqlite3.connect(database)) as connection, connection:
            connection.execute("CREATE TABLE items (value TEXT)")
            connection.execute("INSERT INTO items VALUES ('synthetic')")
        evidence = self.evidence_service.import_files(self.case_dir, [database], "Tester")[0]

        self.assertEqual(self.sqlite_service.list_tables(database), ["items"])
        columns, rows = self.sqlite_service.preview_table(database, "items")
        self.assertEqual((columns, rows), (["value"], [["synthetic"]]))
        self.audit_service.record_event(self.case_dir, "Tester", "raw_database_viewed", {
            "evidence_id": evidence["evidence_id"], "table": "items", "rows_shown": len(rows),
        })
        events = self.audit_service.list_events(self.case_dir)
        self.assertTrue(any(event["action"] == "raw_database_viewed" for event in events))
        with closing(sqlite3.connect(database)) as connection:
            self.assertEqual(connection.execute("SELECT value FROM items").fetchone()[0], "synthetic")


if __name__ == "__main__":
    unittest.main()

