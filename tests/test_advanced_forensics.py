
import hashlib

import pytest

from cybrot.disk_forensics.image_reader import (
    DiskImageReader,
    InvalidImageError,
)

from cybrot.disk_forensics.recovery_manifest import (
    create_recovery_manifest,
)

from cybrot.disk_forensics.manifest_verifier import (
    verify_recovery_manifest,
)

from cybrot.application.services.timeline_analytics import (
    TimelineAnalytics,
)


def test_image_metadata(tmp_path):
    image = tmp_path / "test.img"
    data = b"CYBROT SYNTHETIC EVIDENCE"
    image.write_bytes(data)

    reader = DiskImageReader(image)
    metadata = reader.get_metadata()

    assert metadata.size_bytes == len(data)
    assert metadata.sha256 == hashlib.sha256(
        data
    ).hexdigest()


def test_read_range(tmp_path):
    image = tmp_path / "test.img"
    image.write_bytes(b"0123456789")

    reader = DiskImageReader(image)

    assert reader.read_at(2, 4) == b"2345"


def test_invalid_range(tmp_path):
    image = tmp_path / "test.img"
    image.write_bytes(b"123")

    reader = DiskImageReader(image)

    with pytest.raises(InvalidImageError):
        reader.read_at(2, 10)


def test_image_integrity(tmp_path):
    image = tmp_path / "test.img"
    image.write_bytes(b"Original evidence")

    reader = DiskImageReader(image)
    original_hash = reader.get_metadata().sha256

    assert reader.verify_integrity(original_hash)

    image.write_bytes(b"Modified evidence")

    assert not reader.verify_integrity(original_hash)


def test_manifest_verification(tmp_path):
    evidence = tmp_path / "sample.txt"
    evidence.write_text("Synthetic evidence")

    create_recovery_manifest(
        tmp_path,
        source_image_sha256="a" * 64,
    )

    result = verify_recovery_manifest(tmp_path)

    assert result["integrity_passed"]
    assert result["total_verified"] == 1


def test_modified_evidence(tmp_path):
    evidence = tmp_path / "sample.txt"
    evidence.write_text("Original")

    create_recovery_manifest(
        tmp_path,
        source_image_sha256="a" * 64,
    )

    evidence.write_text("Modified")

    result = verify_recovery_manifest(tmp_path)

    assert not result["integrity_passed"]
    assert "sample.txt" in result["modified"]


def test_missing_evidence(tmp_path):
    evidence = tmp_path / "sample.txt"
    evidence.write_text("Original")

    create_recovery_manifest(
        tmp_path,
        source_image_sha256="a" * 64,
    )

    evidence.unlink()

    result = verify_recovery_manifest(tmp_path)

    assert not result["integrity_passed"]
    assert "sample.txt" in result["missing"]


def test_timeline_analytics():
    events = [
        {
            "timestamp": "2026-01-01T10:00:00Z",
            "category": "File",
            "source": "Synthetic",
        },
        {
            "timestamp": "2026-01-01T11:00:00Z",
            "category": "Database",
            "source": "Synthetic",
        },
    ]

    result = TimelineAnalytics().analyze(events)

    assert result["total_events"] == 2
    assert result["daily_activity"]["2026-01-01"] == 2
    assert result["invalid_events"] == 0
