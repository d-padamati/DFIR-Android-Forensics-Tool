"""Regression coverage for case and evidence persistence."""

import hashlib
import json
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from cybrot.case_store import (
    DB_NAME,
    create_case,
    import_evidence,
    list_artifacts,
    list_audit_events,
    list_evidence,
    open_case,
    store_analysis_results,
    verify_evidence,
)


class CaseStoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[1])
        self.root = Path(self.temp.name)
        self.case_dir = self.root / "case"
        create_case(self.case_dir, case_id="CF-001", name="Demo", examiner="Examiner")

    def tearDown(self):
        self.temp.cleanup()

    def test_create_and_reopen_case(self):
        case = open_case(self.case_dir)
        self.assertEqual(case["case_id"], "CF-001")
        self.assertEqual(case["examiner"], "Examiner")
        self.assertEqual(Path(case["directory"]), self.case_dir.resolve())
        self.assertTrue((self.case_dir / DB_NAME).is_file())

    def test_import_references_source_and_hashes_it(self):
        source = self.root / "sample.bin"
        payload = b"synthetic evidence\x00bytes"
        source.write_bytes(payload)

        imported = import_evidence(self.case_dir, [source], "Examiner")[0]

        self.assertEqual(imported["copy_mode"], "reference")
        self.assertEqual(imported["source_path"], str(source.resolve()))
        self.assertEqual(imported["sha256"], hashlib.sha256(payload).hexdigest())
        self.assertEqual(source.read_bytes(), payload)
        self.assertEqual(list_evidence(self.case_dir)[0]["evidence_id"], imported["evidence_id"])

    def test_verify_detects_match_then_mismatch(self):
        source = self.root / "sample.txt"
        source.write_text("original", encoding="utf-8")
        item = import_evidence(self.case_dir, [source], "Examiner")[0]

        self.assertEqual(verify_evidence(self.case_dir, item["evidence_id"], "Examiner")["status"], "match")
        source.write_text("changed", encoding="utf-8")
        self.assertEqual(verify_evidence(self.case_dir, item["evidence_id"], "Examiner")["status"], "mismatch")

    def test_analysis_records_keep_source_and_parser_provenance(self):
        source = self.root / "db.sqlite"
        source.write_bytes(b"fixture")
        item = import_evidence(self.case_dir, [source], "Examiner")[0]
        store_analysis_results(
            self.case_dir,
            item["evidence_id"],
            parser_id="test.parser",
            parser_version="1.2.3",
            records=[{
                "artifact_type": "message", "title": "Synthetic", "event_time": None,
                "source_locator": "sms.rowid=1", "details": {"body": "hello"},
            }],
            actor="Examiner",
        )

        records = list_artifacts(self.case_dir)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["parser_version"], "1.2.3")
        self.assertEqual(records[0]["details"]["body"], "hello")
        self.assertTrue(any(row["action"] == "evidence_analyzed" for row in list_audit_events(self.case_dir)))

    def test_v1_case_migrates_to_schema_v2(self):
        db_path = self.case_dir / DB_NAME
        with closing(sqlite3.connect(db_path)) as conn, conn:
            conn.execute("UPDATE case_metadata SET value=? WHERE key='schema_version'", (json.dumps(1),))
            conn.execute("DROP TABLE parsed_artifacts")
            conn.commit()

        case = open_case(self.case_dir)

        self.assertEqual(case["schema_version"], 2)
        with closing(sqlite3.connect(db_path)) as conn, conn:
            self.assertIsNotNone(conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='parsed_artifacts'"
            ).fetchone())


if __name__ == "__main__":
    unittest.main()

