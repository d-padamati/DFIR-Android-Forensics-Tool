"""Read-only helpers for inspecting SQLite evidence files."""

from __future__ import annotations

import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Any


def _quote(identifier: str) -> str:
    return '"' + identifier.replace('"', '""') + '"'


def _connect_read_only(path: Path) -> sqlite3.Connection:
    connection = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA query_only=ON")
    return connection


def list_tables(path: Path) -> list[str]:
    with closing(_connect_read_only(path)) as connection:
        return [row[0] for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]


def table_preview(path: Path, table: str, limit: int = 200) -> tuple[list[str], list[list[Any]]]:
    with closing(_connect_read_only(path)) as connection:
        allowed = {row[0] for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table'")}
        if table not in allowed:
            raise ValueError("That table is not present in the selected evidence database.")
        columns = [row[1] for row in connection.execute(f"PRAGMA table_info({_quote(table)})")]
        rows = connection.execute(f"SELECT * FROM {_quote(table)} LIMIT ?", (limit,)).fetchall()
        values = []
        for row in rows:
            values.append(["[binary data]" if isinstance(value, bytes) else value for value in row])
        return columns, values

