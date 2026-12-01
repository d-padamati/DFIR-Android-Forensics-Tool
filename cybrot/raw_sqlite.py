
"""Read-only SQLite evidence inspection."""

from __future__ import annotations

import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Any


MAX_PREVIEW_ROWS = 10000


def _quote(identifier: str) -> str:
    return '"' + identifier.replace('"', '""') + '"'


def _connect_read_only(path: Path) -> sqlite3.Connection:
    path = Path(path).expanduser()

    if path.is_symlink() or not path.is_file():
        raise ValueError("Invalid SQLite evidence file.")

    connection = sqlite3.connect(
        path.resolve().as_uri() + "?mode=ro",
        uri=True,
        timeout=10,
    )

    try:
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA query_only=ON")
        connection.execute("PRAGMA trusted_schema=OFF")
    except Exception:
        connection.close()
        raise

    return connection


def _allowed_tables(connection):
    return {
        row[0]
        for row in connection.execute(
            "SELECT name FROM sqlite_master "
            "WHERE type='table'"
        )
    }


def _validate_table(connection, table):
    if table not in _allowed_tables(connection):
        raise ValueError(
            "That table is not present in the "
            "selected evidence database."
        )


def list_tables(path: Path) -> list[str]:
    with closing(_connect_read_only(path)) as connection:
        return sorted(_allowed_tables(connection))


def table_preview(
    path: Path,
    table: str,
    limit: int = 200,
) -> tuple[list[str], list[list[Any]]]:

    if (
        isinstance(limit, bool)
        or not isinstance(limit, int)
        or not 1 <= limit <= MAX_PREVIEW_ROWS
    ):
        raise ValueError("Invalid preview row limit.")

    with closing(_connect_read_only(path)) as connection:

        _validate_table(connection, table)

        cursor = connection.execute(
            f"SELECT * FROM {_quote(table)} LIMIT ?",
            (limit,),
        )

        columns = [
            item[0] for item in cursor.description
        ]

        values = [
            [
                "[binary data]"
                if isinstance(value, bytes)
                else value
                for value in row
            ]
            for row in cursor
        ]

        return columns, values


def table_schema(path: Path, table: str) -> list[dict]:
    with closing(_connect_read_only(path)) as connection:

        _validate_table(connection, table)

        rows = connection.execute(
            f"PRAGMA table_info({_quote(table)})"
        )

        return [
            {
                "column_id": row[0],
                "name": row[1],
                "data_type": row[2],
                "not_null": bool(row[3]),
                "default_value": row[4],
                "primary_key": row[5],
            }
            for row in rows
        ]


def database_integrity(path: Path) -> dict:
    with closing(_connect_read_only(path)) as connection:

        messages = [
            row[0]
            for row in connection.execute(
                "PRAGMA quick_check"
            )
        ]

        return {
            "passed": messages == ["ok"],
            "messages": messages,
        }


def database_statistics(path: Path) -> dict:
    path = Path(path)

    with closing(_connect_read_only(path)) as connection:

        page_size = connection.execute(
            "PRAGMA page_size"
        ).fetchone()[0]

        page_count = connection.execute(
            "PRAGMA page_count"
        ).fetchone()[0]

        freelist_count = connection.execute(
            "PRAGMA freelist_count"
        ).fetchone()[0]

        tables = sorted(_allowed_tables(connection))

        return {
            "file_name": path.name,
            "file_size_bytes": path.stat().st_size,
            "page_size": page_size,
            "page_count": page_count,
            "freelist_pages": freelist_count,
            "freelist_bytes": freelist_count * page_size,
            "table_count": len(tables),
            "tables": tables,
        }


def table_statistics(path: Path, table: str) -> dict:
    with closing(_connect_read_only(path)) as connection:

        _validate_table(connection, table)

        count = connection.execute(
            f"SELECT COUNT(*) FROM {_quote(table)}"
        ).fetchone()[0]

        columns = connection.execute(
            f"PRAGMA table_info({_quote(table)})"
        ).fetchall()

        return {
            "table": table,
            "row_count": count,
            "column_count": len(columns),
        }


def database_header(path: Path) -> dict:
    """Inspect the main file header, not the logical WAL snapshot."""
    path = Path(path).expanduser()
    if path.is_symlink() or not path.is_file():
        raise ValueError("Invalid SQLite evidence file.")
    with path.open("rb") as stream:
        header = stream.read(100)
    if len(header) != 100 or header[:16] != b"SQLite format 3\x00":
        raise ValueError("Invalid SQLite header.")
    size = int.from_bytes(header[16:18], "big")
    size = 65536 if size == 1 else size
    if size < 512 or size > 65536 or size & (size - 1):
        raise ValueError("Invalid SQLite page size.")
    return {"page_size": size, "write_version": header[18],
            "read_version": header[19],
            "header_page_count": int.from_bytes(header[28:32], "big"),
            "note": "Main file header; may differ from logical database state."}


def sidecar_inventory(path: Path) -> dict:
    """Report sidecar presence only; do not read their contents."""
    path = Path(path).expanduser()
    if path.is_symlink() or not path.is_file():
        raise ValueError("Invalid SQLite evidence file.")
    result = {}
    for suffix in ("-wal", "-shm", "-journal"):
        candidate = path.with_name(path.name + suffix)
        result[suffix] = {"present": candidate.exists() or candidate.is_symlink(),
                          "regular_file": not candidate.is_symlink() and candidate.is_file()}
    return result
