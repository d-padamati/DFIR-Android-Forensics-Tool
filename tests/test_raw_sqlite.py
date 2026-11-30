"""Read-only SQLite evidence viewer tests."""

import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from cybrot.raw_sqlite import list_tables, table_preview


class RawSQLiteTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[1])
        self.path = Path(self.temp.name) / "evidence.sqlite"
        with closing(sqlite3.connect(self.path)) as conn, conn:
            conn.execute('CREATE TABLE "messages" (id INTEGER PRIMARY KEY, body TEXT, payload BLOB)')
            conn.execute('INSERT INTO messages(body, payload) VALUES (?, ?)', ("synthetic", b"secret-bytes"))

    def tearDown(self):
        self.temp.cleanup()

    def test_lists_and_previews_tables_without_returning_blob_contents(self):
        self.assertEqual(list_tables(self.path), ["messages"])
        columns, rows = table_preview(self.path, "messages")
        self.assertEqual(columns, ["id", "body", "payload"])
        self.assertEqual(rows[0], [1, "synthetic", "[binary data]"])

    def test_rejects_table_name_not_in_database(self):
        with self.assertRaisesRegex(ValueError, "not present"):
            table_preview(self.path, 'messages"; DROP TABLE messages;--')
        self.assertEqual(list_tables(self.path), ["messages"])


if __name__ == "__main__":
    unittest.main()

