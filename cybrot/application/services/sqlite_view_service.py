"""Read-only SQLite evidence inspection use cases."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from cybrot import raw_sqlite


class SQLiteViewService:
    def list_tables(self, evidence_path: Path) -> list[str]:
        return raw_sqlite.list_tables(evidence_path)

    def preview_table(self, evidence_path: Path, table: str,
                      limit: int = 200) -> tuple[list[str], list[list[Any]]]:
        return raw_sqlite.table_preview(evidence_path, table, limit)

