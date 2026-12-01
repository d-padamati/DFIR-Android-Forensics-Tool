
"""Basic validation of controlled file samples."""

from pathlib import Path
import hashlib
import zipfile
import io
import struct
import zlib


class FormatValidator:

    MAX_FILE_SIZE = 16 * 1024 * 1024

    @staticmethod
    def validate_png(data):

        if not data.startswith(b"\x89PNG\r\n\x1a\n"):
            return False

        position = 8
        first = True
        has_idat = False

        while position + 12 <= len(data):

            size = struct.unpack(
                ">I", data[position:position + 4]
            )[0]

            end = position + 12 + size

            if end > len(data):
                return False

            chunk_type = data[position + 4:position + 8]
            payload = data[position + 8:end - 4]

            expected_crc = struct.unpack(
                ">I", data[end - 4:end]
            )[0]

            actual_crc = zlib.crc32(
                chunk_type + payload
            ) & 0xffffffff

            if expected_crc != actual_crc:
                return False

            if first:
                if chunk_type != b"IHDR" or size != 13:
                    return False

                first = False

            if chunk_type == b"IDAT":
                has_idat = True

            if chunk_type == b"IEND":
                return (
                    size == 0
                    and has_idat
                    and end == len(data)
                )

            position = end

        return False

    @staticmethod
    def validate_jpeg(data):

        return (
            len(data) >= 5
            and data.startswith(b"\xff\xd8\xff")
            and data.endswith(b"\xff\xd9")
        )

    @staticmethod
    def validate_pdf(data):

        return (
            data.startswith(b"%PDF-")
            and data.rstrip().endswith(b"%%EOF")
        )

    @staticmethod
    def validate_zip(data):

        try:
            with zipfile.ZipFile(io.BytesIO(data)) as archive:
                archive.infolist()
                return True

        except (
            zipfile.BadZipFile,
            ValueError,
            OSError,
        ):
            return False

    @classmethod
    def inspect(cls, path):

        path = Path(path)

        if path.is_symlink() or not path.is_file():
            raise ValueError("Select a regular sample file.")

        with path.open("rb") as stream:
            data = stream.read(cls.MAX_FILE_SIZE + 1)

        if len(data) > cls.MAX_FILE_SIZE:
            raise ValueError("Sample exceeds 16 MiB limit.")

        detected_type = "Unknown"
        valid = False

        if data.startswith(b"\x89PNG\r\n\x1a\n"):
            detected_type = "PNG"
            valid = cls.validate_png(data)

        elif data.startswith(b"\xff\xd8\xff"):
            detected_type = "JPEG"
            valid = cls.validate_jpeg(data)

        elif data.startswith(b"%PDF-"):
            detected_type = "PDF"
            valid = cls.validate_pdf(data)

        elif data.startswith(
            (b"PK\x03\x04", b"PK\x05\x06")
        ):
            detected_type = "ZIP"
            valid = cls.validate_zip(data)

        return {
            "file_name": path.name,
            "detected_type": detected_type,
            "basic_validation_passed": valid,
            "size_bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
        }
