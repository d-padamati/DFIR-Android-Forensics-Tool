
"""Controlled synthetic file carving and validation."""

from dataclasses import dataclass
import hashlib
from pathlib import Path

from cybrot.disk_forensics.image_reader import (
    DiskImageReader,
    ImageIntegrityError,
)

from cybrot.disk_forensics.carving_signatures import (
    SIGNATURES,
)

from cybrot.disk_forensics.recovery_manifest import (
    create_recovery_manifest,
)


class CarvingError(RuntimeError):
    """Raised when carving cannot complete safely."""


@dataclass(frozen=True)
class CarvedFile:
    file_name: str
    file_type: str
    offset: int
    size_bytes: int
    sha256: str


@dataclass(frozen=True)
class CarvingResult:
    source_sha256: str
    recovered_files: tuple[CarvedFile, ...]
    manifest_path: str


class FileCarver:

    MAX_IMAGE_SIZE = 32 * 1024 * 1024
    MAX_RECOVERED_FILES = 100

    def __init__(self, image_path):

        self.reader = DiskImageReader(image_path)

    def carve(self, output_directory):

        root = Path(output_directory).expanduser()

        if root.is_symlink() or not root.is_dir():
            raise CarvingError(
                "Choose an existing non-symlink directory."
            )

        root = root.resolve()

        if any(root.iterdir()):
            raise CarvingError(
                "Carving destination must be empty."
            )

        if self.reader.path.resolve().is_relative_to(root):
            raise CarvingError(
                "Destination cannot contain source evidence."
            )

        if self.reader.get_size() > self.MAX_IMAGE_SIZE:
            raise CarvingError(
                "Synthetic test images must not exceed 32 MiB."
            )

        metadata = self.reader.get_metadata()

        if metadata.size_bytes > self.MAX_IMAGE_SIZE:
            raise CarvingError("Image exceeds test size limit.")

        data = self.reader.read_at(
            0,
            metadata.size_bytes,
        )

        if hashlib.sha256(data).hexdigest() != metadata.sha256:
            raise ImageIntegrityError(
                "Source changed before carving."
            )

        recovered = []
        created = []

        try:

            for signature in SIGNATURES:

                position = 0

                while position < len(data):

                    start = data.find(
                        signature.header,
                        position,
                    )

                    if start == -1:
                        break

                    payload_start = (
                        start + len(signature.header)
                    )

                    search_end = min(
                        len(data),
                        start + signature.max_size,
                    )

                    footer = data.find(
                        signature.footer,
                        payload_start,
                        search_end,
                    )

                    if footer == -1:
                        position = payload_start
                        continue

                    end = footer + len(signature.footer)

                    nested = data.find(
                        signature.header,
                        payload_start,
                        footer,
                    )

                    if nested != -1:
                        position = nested
                        continue

                    if len(recovered) >= self.MAX_RECOVERED_FILES:
                        raise CarvingError(
                            "Recovery count limit exceeded."
                        )

                    content = data[start:end]

                    filename = (
                        f"carved_{start:012x}."
                        f"{signature.extension}"
                    )

                    destination = root / filename

                    with destination.open("xb") as stream:
                        created.append(destination)
                        stream.write(content)

                    recovered.append(
                        CarvedFile(
                            file_name=filename,
                            file_type=signature.name,
                            offset=start,
                            size_bytes=len(content),
                            sha256=hashlib.sha256(
                                content
                            ).hexdigest(),
                        )
                    )

                    position = end

            if not self.reader.verify_integrity(
                metadata.sha256
            ):
                raise ImageIntegrityError(
                    "Source image changed during carving."
                )

            manifest = create_recovery_manifest(
                root,
                metadata.sha256,
            )

            return CarvingResult(
                source_sha256=metadata.sha256,
                recovered_files=tuple(recovered),
                manifest_path=str(manifest),
            )

        except Exception:

            for path in created:
                path.unlink(missing_ok=True)

            raise
