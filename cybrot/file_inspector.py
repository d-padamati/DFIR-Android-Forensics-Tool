
"""Read-only file inspection utilities."""

from __future__ import annotations

import hashlib
import hmac
from pathlib import Path
from datetime import datetime, timezone


SIGNATURES = (
    (b"\x89PNG\r\n\x1a\n", "PNG image", (".png",)),
    (b"\xff\xd8\xff", "JPEG image", (".jpg", ".jpeg")),
    (b"%PDF-", "PDF document", (".pdf",)),
    (b"PK\x03\x04", "ZIP container", (
        ".zip", ".apk", ".docx", ".xlsx", ".pptx"
    )),
    (b"SQLite format 3\x00", "SQLite database", (
        ".db", ".sqlite", ".sqlite3"
    )),
    (b"GIF87a", "GIF image", (".gif",)),
    (b"GIF89a", "GIF image", (".gif",)),
    (b"BM", "BMP image", (".bmp",)),
    (b"\x1f\x8b", "GZIP archive", (".gz",)),
)


class FileInspector:

    MAX_PREVIEW = 4096

    def __init__(self, path: Path):
        self.path = Path(path).expanduser()

        if self.path.is_symlink():
            raise ValueError("Symbolic links are not supported.")

        if not self.path.is_file():
            raise ValueError("Select a regular file.")

    def detect_type(self) -> dict:

        with self.path.open("rb") as source:
            header = source.read(32)

        for signature, name, extensions in SIGNATURES:

            if header.startswith(signature):

                return {
                    "detected_type": name,
                    "signature": signature.hex(" ").upper(),
                    "extension": self.path.suffix.lower(),
                    "extension_mismatch": (
                        self.path.suffix.lower()
                        not in extensions
                    ),
                }

        return {
            "detected_type": "Unknown",
            "signature": header[:16].hex(" ").upper(),
            "extension": self.path.suffix.lower(),
            "extension_mismatch": None,
        }

    def metadata(self) -> dict:

        stat = self.path.stat()

        return {
            "file_name": self.path.name,
            "path": str(self.path.resolve()),
            "size_bytes": stat.st_size,
            "modified_utc": datetime.fromtimestamp(
                stat.st_mtime,
                tz=timezone.utc,
            ).isoformat(),
            **self.detect_type(),
        }

    def sha256(self) -> str:

        before = self.path.stat()
        digest = hashlib.sha256()

        with self.path.open("rb") as source:

            while True:
                chunk = source.read(1024 * 1024)

                if not chunk:
                    break

                digest.update(chunk)

        after = self.path.stat()

        if (
            before.st_size != after.st_size
            or before.st_mtime_ns != after.st_mtime_ns
            or before.st_ino != after.st_ino
        ):
            raise RuntimeError(
                "Source changed during hashing."
            )

        return digest.hexdigest()

    def verify_integrity(self, expected_hash: str) -> dict:

        expected_hash = expected_hash.strip().lower()

        if (
            len(expected_hash) != 64
            or any(
                char not in "0123456789abcdef"
                for char in expected_hash
            )
        ):
            raise ValueError("Invalid SHA-256 hash.")

        actual_hash = self.sha256()

        return {
            "expected_sha256": expected_hash,
            "actual_sha256": actual_hash,
            "integrity_passed": hmac.compare_digest(
                expected_hash,
                actual_hash,
            ),
        }

    def hex_preview(
        self,
        offset: int = 0,
        length: int = 512,
    ) -> str:

        if (
            type(offset) is not int
            or type(length) is not int
            or offset < 0
            or not 1 <= length <= self.MAX_PREVIEW
        ):
            raise ValueError("Invalid preview range.")

        if offset > self.path.stat().st_size:
            raise ValueError("Offset exceeds file size.")

        with self.path.open("rb") as source:
            source.seek(offset)
            data = source.read(length)

        lines = [
            "OFFSET            HEX DATA"
            "                                         ASCII",
            "-" * 85,
        ]

        for index in range(0, len(data), 16):

            block = data[index:index + 16]

            hex_data = " ".join(
                f"{value:02X}" for value in block
            )

            ascii_data = "".join(
                chr(value) if 32 <= value <= 126 else "."
                for value in block
            )

            lines.append(
                f"{offset + index:016X}  "
                f"{hex_data:<47}  "
                f"{ascii_data}"
            )

        return "\n".join(lines)
