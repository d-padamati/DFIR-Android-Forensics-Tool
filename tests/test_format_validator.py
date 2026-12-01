
import io
import struct
import zipfile
import zlib

from cybrot.disk_forensics.format_validator import (
    FormatValidator,
)


def png_chunk(kind, payload):

    return (
        struct.pack(">I", len(payload))
        + kind
        + payload
        + struct.pack(
            ">I",
            zlib.crc32(kind + payload) & 0xffffffff,
        )
    )


def sample_png():

    header = struct.pack(
        ">IIBBBBB",
        1, 1, 8, 2, 0, 0, 0,
    )

    pixels = zlib.compress(b"\x00\xff\x00\x00")

    return (
        b"\x89PNG\r\n\x1a\n"
        + png_chunk(b"IHDR", header)
        + png_chunk(b"IDAT", pixels)
        + png_chunk(b"IEND", b"")
    )


def test_valid_png():
    assert FormatValidator.validate_png(sample_png())


def test_invalid_png():
    assert not FormatValidator.validate_png(
        b"\x89PNG\r\n\x1a\n"
    )


def test_corrupted_png():

    data = bytearray(sample_png())
    data[-1] ^= 1

    assert not FormatValidator.validate_png(bytes(data))


def test_jpeg_markers():

    assert FormatValidator.validate_jpeg(
        b"\xff\xd8\xffTEST\xff\xd9"
    )


def test_incomplete_jpeg():

    assert not FormatValidator.validate_jpeg(
        b"\xff\xd8\xffTEST"
    )


def test_pdf_markers():

    assert FormatValidator.validate_pdf(
        b"%PDF-1.4\nSynthetic sample\n%%EOF"
    )


def test_incomplete_pdf():

    assert not FormatValidator.validate_pdf(
        b"%PDF-1.4\nIncomplete"
    )


def test_valid_zip():

    buffer = io.BytesIO()

    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr(
            "sample.txt",
            "Synthetic test data",
        )

    assert FormatValidator.validate_zip(
        buffer.getvalue()
    )


def test_invalid_zip():

    assert not FormatValidator.validate_zip(
        b"PK\x03\x04INVALID"
    )


def test_file_inspection(tmp_path):

    path = tmp_path / "sample.png"
    path.write_bytes(sample_png())

    result = FormatValidator.inspect(path)

    assert result["detected_type"] == "PNG"
    assert result["basic_validation_passed"] is True


def test_unknown_file(tmp_path):

    path = tmp_path / "sample.bin"
    path.write_bytes(b"UNKNOWN")

    result = FormatValidator.inspect(path)

    assert result["detected_type"] == "Unknown"
    assert result["basic_validation_passed"] is False


def test_source_unchanged(tmp_path):

    path = tmp_path / "sample.png"
    original = sample_png()

    path.write_bytes(original)

    FormatValidator.inspect(path)

    assert path.read_bytes() == original
