"""Tests for read-only disk image access."""

import hashlib

import pytest

from cybrot.disk_forensics.image_reader import (
    DiskImageReader,
    ImageIntegrityError,
    InvalidImageError,
)


def test_image_metadata_and_sha256(tmp_path):
    image = tmp_path / "sample.img"
    content = b"CYBROT-FORENSICS-IMAGE"
    image.write_bytes(content)

    metadata = DiskImageReader(image).get_metadata()

    assert metadata.size_bytes == len(content)
    assert metadata.sha256 == hashlib.sha256(content).hexdigest()


def test_read_at_returns_requested_bytes(tmp_path):
    image = tmp_path / "sample.img"
    image.write_bytes(b"0123456789")

    reader = DiskImageReader(image)

    assert reader.read_at(2, 4) == b"2345"


def test_read_at_rejects_out_of_bounds_range(tmp_path):
    image = tmp_path / "sample.img"
    image.write_bytes(b"12345")

    with pytest.raises(InvalidImageError):
        DiskImageReader(image).read_at(4, 3)


def test_reader_does_not_modify_image(tmp_path):
    image = tmp_path / "sample.img"
    original = b"Original forensic evidence"
    image.write_bytes(original)

    reader = DiskImageReader(image)
    reader.get_metadata()
    reader.read_at(0, 8)

    assert image.read_bytes() == original


def test_reader_rejects_missing_image(tmp_path):
    reader = DiskImageReader(tmp_path / "missing.img")

    with pytest.raises(InvalidImageError):
        reader.get_metadata()


def test_reader_rejects_invalid_chunk_size(tmp_path):
    with pytest.raises(ValueError):
        DiskImageReader(tmp_path / "sample.img", chunk_size=0)
