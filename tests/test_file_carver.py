
"""Controlled synthetic carving tests."""

import hashlib
import json

import pytest

from cybrot.disk_forensics.file_carver import (
    FileCarver,
    CarvingError,
)


HEADER = b"CYBROT_SAMPLE_START"
FOOTER = b"CYBROT_SAMPLE_END"

SAMPLE = HEADER + b"Synthetic test data" + FOOTER


@pytest.fixture
def evidence(tmp_path):

    image = tmp_path / "synthetic.img"
    image.write_bytes(b"\x00" * 128 + SAMPLE)

    destination = tmp_path / "recovered"
    destination.mkdir()

    return image, destination


def test_carve_sample(evidence):

    image, destination = evidence

    result = FileCarver(image).carve(destination)

    assert len(result.recovered_files) == 1

    recovered = result.recovered_files[0]

    assert (
        destination / recovered.file_name
    ).read_bytes() == SAMPLE


def test_source_offset(evidence):

    image, destination = evidence

    result = FileCarver(image).carve(destination)

    assert result.recovered_files[0].offset == 128


def test_recovered_hash(evidence):

    image, destination = evidence

    result = FileCarver(image).carve(destination)

    expected = hashlib.sha256(SAMPLE).hexdigest()

    assert result.recovered_files[0].sha256 == expected


def test_source_unchanged(evidence):

    image, destination = evidence

    before = image.read_bytes()

    FileCarver(image).carve(destination)

    assert image.read_bytes() == before


def test_manifest_created(evidence):

    image, destination = evidence

    FileCarver(image).carve(destination)

    manifest = json.loads(
        (
            destination / "recovery_manifest.json"
        ).read_text(encoding="utf-8")
    )

    assert manifest["recovered_file_count"] == 1

    assert manifest["source_image_sha256"] == (
        hashlib.sha256(image.read_bytes()).hexdigest()
    )


def test_multiple_samples(evidence):

    image, destination = evidence

    image.write_bytes(
        SAMPLE + b"\x00" * 100 + SAMPLE
    )

    result = FileCarver(image).carve(destination)

    assert len(result.recovered_files) == 2


def test_incomplete_sample(evidence):

    image, destination = evidence

    image.write_bytes(HEADER + b"Incomplete")

    result = FileCarver(image).carve(destination)

    assert len(result.recovered_files) == 0


def test_no_matching_signature(evidence):

    image, destination = evidence

    image.write_bytes(b"\x00" * 4096)

    result = FileCarver(image).carve(destination)

    assert len(result.recovered_files) == 0


def test_nonempty_destination(evidence):

    image, destination = evidence

    (destination / "existing.txt").write_text(
        "Existing data"
    )

    with pytest.raises(CarvingError):
        FileCarver(image).carve(destination)


def test_nested_header(evidence):

    image, destination = evidence

    image.write_bytes(
        HEADER + b"Incomplete" + SAMPLE
    )

    result = FileCarver(image).carve(destination)

    assert len(result.recovered_files) == 1

    recovered = result.recovered_files[0]

    assert (
        destination / recovered.file_name
    ).read_bytes() == SAMPLE
