
"""Read-only SQLite evidence inspection use cases."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from cybrot import raw_sqlite


class SQLiteViewService:

    def list_tables(
        self,
        evidence_path: Path,
    ) -> list[str]:

        return raw_sqlite.list_tables(evidence_path)

    def preview_table(
        self,
        evidence_path: Path,
        table: str,
        limit: int = 200,
    ) -> tuple[list[str], list[list[Any]]]:

        return raw_sqlite.table_preview(
            evidence_path,
            table,
            limit,
        )

    def get_schema(
        self,
        evidence_path: Path,
        table: str,
    ) -> list[dict]:

        return raw_sqlite.table_schema(
            evidence_path,
            table,
        )

    def check_integrity(
        self,
        evidence_path: Path,
    ) -> dict:

        return raw_sqlite.database_integrity(
            evidence_path
        )

    def get_database_statistics(
        self,
        evidence_path: Path,
    ) -> dict:

        return raw_sqlite.database_statistics(
            evidence_path
        )

    def get_table_statistics(
        self,
        evidence_path: Path,
        table: str,
    ) -> dict:

        return raw_sqlite.table_statistics(
            evidence_path,
            table,
        )

    def get_header(self, evidence_path: Path) -> dict:
        return raw_sqlite.database_header(evidence_path)

    def get_sidecars(self, evidence_path: Path) -> dict:
        return raw_sqlite.sidecar_inventory(evidence_path)
