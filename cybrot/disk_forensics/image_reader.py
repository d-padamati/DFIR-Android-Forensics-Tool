
"""Cross-platform read-only disk image access."""

from dataclasses import dataclass
import hashlib
import hmac
import os
import stat
from pathlib import Path
from typing import BinaryIO


class ImageIntegrityError(RuntimeError):
    """Raised when source evidence changes during reading."""


class InvalidImageError(ValueError):
    """Raised when an image or read range is invalid."""


@dataclass(frozen=True)
class ImageMetadata:
    path: str
    size_bytes: int
    sha256: str


class DiskImageReader:
    """Read-only disk image reader for Windows, Linux and macOS."""

    def __init__(
        self,
        image_path: str | Path,
        chunk_size: int = 1024 * 1024,
    ):
        self.path = Path(image_path).expanduser().absolute()

        if (
            isinstance(chunk_size, bool)
            or not isinstance(chunk_size, int)
            or chunk_size <= 0
        ):
            raise ValueError(
                "chunk_size must be a positive integer."
            )

        self.chunk_size = chunk_size

    def _validate_path(self) -> None:
        if self.path.is_symlink():
            raise InvalidImageError(
                "Symbolic-link image paths are not accepted."
            )

        if not self.path.is_file():
            raise InvalidImageError(
                "Image must be an existing regular file."
            )

    @staticmethod
    def _signature(file_handle: BinaryIO) -> tuple:
        info = os.fstat(file_handle.fileno())

        if not stat.S_ISREG(info.st_mode):
            raise InvalidImageError(
                "Evidence must be a regular file."
            )

        return (
            info.st_dev,
            info.st_ino,
            info.st_size,
            info.st_mtime_ns,
        )

    def _check_unchanged(
        self,
        file_handle: BinaryIO,
        original_signature: tuple,
    ) -> None:

        if self._signature(file_handle) != original_signature:
            raise ImageIntegrityError(
                "Image changed during the read operation."
            )

        try:
            if self.path.is_symlink():
                raise ImageIntegrityError(
                    "Evidence path became a symbolic link."
                )

            # Compare metadata using the same API for
            # both file handles on every platform.
            with self.path.open("rb") as current:
                current_signature = self._signature(current)

                if current_signature != original_signature:
                    raise ImageIntegrityError(
                        "Source image was replaced or modified."
                    )

        except OSError as exc:
            raise ImageIntegrityError(
                "Evidence path became unavailable."
            ) from exc

        if self._signature(file_handle) != original_signature:
            raise ImageIntegrityError(
                "Image changed during integrity verification."
            )

    def get_metadata(self) -> ImageMetadata:
        """Calculate image size and SHA-256."""

        self._validate_path()

        digest = hashlib.sha256()

        with self.path.open("rb") as image:
            original = self._signature(image)

            self._check_unchanged(image, original)

            total_bytes = 0

            while True:
                chunk = image.read(self.chunk_size)

                if not chunk:
                    break

                digest.update(chunk)
                total_bytes += len(chunk)

            if total_bytes != original[2]:
                raise ImageIntegrityError(
                    "Image size changed during hashing."
                )

            self._check_unchanged(image, original)

        return ImageMetadata(
            path=str(self.path),
            size_bytes=original[2],
            sha256=digest.hexdigest(),
        )

    def read_at(self, offset: int, length: int) -> bytes:
        """Read an exact byte range without modifying evidence."""

        for name, value in (
            ("offset", offset),
            ("length", length),
        ):
            if (
                isinstance(value, bool)
                or not isinstance(value, int)
                or value < 0
            ):
                raise InvalidImageError(
                    f"{name} must be a non-negative integer."
                )

        self._validate_path()

        with self.path.open("rb") as image:
            original = self._signature(image)

            self._check_unchanged(image, original)

            image_size = original[2]

            if (
                offset > image_size
                or length > image_size - offset
            ):
                raise InvalidImageError(
                    "Requested byte range is outside the image."
                )

            image.seek(offset)
            data = image.read(length)

            if len(data) != length:
                raise ImageIntegrityError(
                    "Could not read the requested byte range."
                )

            self._check_unchanged(image, original)

            return data

    def verify_integrity(self, expected_sha256: str) -> bool:
        """Compare evidence against a known SHA-256 hash."""

        if (
            not isinstance(expected_sha256, str)
            or len(expected_sha256) != 64
            or any(
                c not in "0123456789abcdefABCDEF"
                for c in expected_sha256
            )
        ):
            raise ValueError("Invalid SHA-256 hash.")

        actual = self.get_metadata().sha256

        return hmac.compare_digest(
            actual,
            expected_sha256.lower(),
        )

    def get_size(self) -> int:
        """Return image size without calculating its hash."""

        self._validate_path()

        with self.path.open("rb") as image:
            original = self._signature(image)

            self._check_unchanged(image, original)

            return original[2]
