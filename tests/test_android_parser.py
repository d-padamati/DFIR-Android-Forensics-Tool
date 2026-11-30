"""Synthetic fixture tests for the supported Android SQLite parser."""

import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from cybrot.android_parser import analyze_evidence
from cybrot.case_store import create_case, import_evidence, list_artifacts


def make_fixture(path: Path) -> None:
    with closing(sqlite3.connect(path)) as conn, conn:
        conn.executescript("""
            CREATE TABLE sms (_id INTEGER PRIMARY KEY, address TEXT, body TEXT, date INTEGER, type INTEGER);
            INSERT INTO sms VALUES (1, '+10000000001', 'Synthetic hello', 1700000000000, 1);
            CREATE TABLE call_log (_id INTEGER PRIMARY KEY, number TEXT, date INTEGER, type INTEGER, duration INTEGER);
            INSERT INTO call_log VALUES (2, '+10000000002', 1700000001000, 2, 30);
            CREATE TABLE urls (id INTEGER PRIMARY KEY, url TEXT, title TEXT, last_visit_time INTEGER, visit_count INTEGER, typed_count INTEGER);
            INSERT INTO urls VALUES (3, 'https://example.invalid/', 'Synthetic page', 13344473600000000, 1, 1);
            CREATE TABLE mimetypes (_id INTEGER PRIMARY KEY, mimetype TEXT);
            INSERT INTO mimetypes VALUES (1, 'vnd.android.cursor.item/name');
            CREATE TABLE data (_id INTEGER PRIMARY KEY, data1 TEXT, mimetype_id INTEGER, raw_contact_id INTEGER);
            INSERT INTO data VALUES (4, 'Synthetic Person', 1, 7);
        """)


class AndroidParserTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[1])
        self.root = Path(self.temp.name)
        self.case_dir = self.root / "case"
        create_case(self.case_dir, case_id="CF-TEST", name="Synthetic", examiner="Tester")
        self.database = self.root / "android.sqlite"
        make_fixture(self.database)
        self.evidence = import_evidence(self.case_dir, [self.database], "Tester")[0]

    def tearDown(self):
        self.temp.cleanup()

    def test_parses_supported_records_and_provenance(self):
        result = analyze_evidence(self.case_dir, self.evidence["evidence_id"], "Tester")
        artifacts = list_artifacts(self.case_dir)

        self.assertEqual(result["record_count"], 4)
        self.assertEqual({row["artifact_type"] for row in artifacts}, {"message", "call", "browser_visit", "contact"})
        self.assertTrue(all(row["source_locator"] for row in artifacts))
        self.assertTrue(all(row["parser_version"] == result["parser_version"] for row in artifacts))

    def test_rejects_source_that_no_longer_matches_import_hash(self):
        self.database.write_bytes(b"changed after import")

        with self.assertRaisesRegex(ValueError, "does no longer match|no longer matches"):
            analyze_evidence(self.case_dir, self.evidence["evidence_id"], "Tester")
        self.assertEqual(list_artifacts(self.case_dir), [])

    def test_rejects_unsupported_schema(self):
        unsupported = self.root / "unsupported.sqlite"
        with closing(sqlite3.connect(unsupported)) as conn, conn:
            conn.execute("CREATE TABLE random_data (value TEXT)")
        item = import_evidence(self.case_dir, [unsupported], "Tester")[0]

        with self.assertRaisesRegex(ValueError, "No supported"):
            analyze_evidence(self.case_dir, item["evidence_id"], "Tester")


if __name__ == "__main__":
    unittest.main()

