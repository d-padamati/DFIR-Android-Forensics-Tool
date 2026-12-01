
import hashlib

import pytest

from cybrot.file_inspector import FileInspector


@pytest.fixture
def sample_file(tmp_path):

    path = tmp_path / "sample.png"

    path.write_bytes(
        b"\x89PNG\r\n\x1a\n"
        b"SYNTHETIC_TEST_DATA"
    )

    return path


def test_file_metadata(sample_file):

    result = FileInspector(sample_file).metadata()

    assert result["file_name"] == "sample.png"
    assert result["size_bytes"] == sample_file.stat().st_size


def test_png_signature(sample_file):

    result = FileInspector(sample_file).detect_type()

    assert result["detected_type"] == "PNG image"


def test_extension_mismatch(tmp_path):

    path = tmp_path / "sample.txt"
    path.write_bytes(b"\x89PNG\r\n\x1a\n")

    result = FileInspector(path).detect_type()

    assert result["extension_mismatch"] is True


def test_unknown_signature(tmp_path):

    path = tmp_path / "sample.bin"
    path.write_bytes(b"UNKNOWN_SAMPLE")

    result = FileInspector(path).detect_type()

    assert result["detected_type"] == "Unknown"


def test_sha256(sample_file):

    expected = hashlib.sha256(
        sample_file.read_bytes()
    ).hexdigest()

    assert FileInspector(sample_file).sha256() == expected


def test_integrity_passed(sample_file):

    inspector = FileInspector(sample_file)

    result = inspector.verify_integrity(
        inspector.sha256()
    )

    assert result["integrity_passed"] is True


def test_integrity_failed(sample_file):

    result = FileInspector(
        sample_file
    ).verify_integrity("0" * 64)

    assert result["integrity_passed"] is False


def test_invalid_hash(sample_file):

    with pytest.raises(ValueError):

        FileInspector(sample_file).verify_integrity(
            "invalid"
        )


def test_hex_preview(sample_file):

    result = FileInspector(sample_file).hex_preview()

    assert "89 50 4E 47" in result


def test_invalid_offset(sample_file):

    with pytest.raises(ValueError):

        FileInspector(sample_file).hex_preview(-1)


def test_preview_limit(sample_file):

    with pytest.raises(ValueError):

        FileInspector(sample_file).hex_preview(
            length=5000
        )


def test_source_unchanged(sample_file):

    original = sample_file.read_bytes()

    inspector = FileInspector(sample_file)

    inspector.metadata()
    inspector.detect_type()
    inspector.sha256()
    inspector.hex_preview()

    assert sample_file.read_bytes() == original
