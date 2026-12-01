
"""Application service for read-only file inspection."""

from pathlib import Path

from cybrot.file_inspector import FileInspector


class FileInspectorService:

    def get_metadata(self, path: Path) -> dict:
        return FileInspector(path).metadata()

    def identify_type(self, path: Path) -> dict:
        return FileInspector(path).detect_type()

    def calculate_hash(self, path: Path) -> str:
        return FileInspector(path).sha256()

    def verify_integrity(
        self,
        path: Path,
        expected_hash: str,
    ) -> dict:

        return FileInspector(path).verify_integrity(
            expected_hash
        )

    def preview_hex(
        self,
        path: Path,
        offset: int = 0,
        length: int = 512,
    ) -> str:

        return FileInspector(path).hex_preview(
            offset,
            length,
        )
