"""Tests for MBR and GPT partition detection."""

import struct
import uuid
import zlib

import pytest

from cybrot.disk_forensics.image_reader import DiskImageReader
from cybrot.disk_forensics.partition_parser import (
    InvalidPartitionTableError,
    PartitionTableParser,
)


def make_mbr_image(path):
    image = bytearray(100 * 512)
    image[510:512] = b"\x55\xaa"

    entry_offset = 446
    image[entry_offset + 4] = 0x83
    struct.pack_into("<II", image, entry_offset + 8, 1, 20)

    path.write_bytes(image)


def make_gpt_image(path):
    image = bytearray(100 * 512)

    # Protective MBR
    image[510:512] = b"\x55\xaa"
    image[446 + 4] = 0xEE
    struct.pack_into("<II", image, 446 + 8, 1, 99)

    # GPT partition entry array: 128 entries, 128 bytes each
    entries = bytearray(128 * 128)
    entry = memoryview(entries)[:128]

    type_guid = uuid.UUID("c12a7328-f81f-11d2-ba4b-00a0c93ec93b")
    unique_guid = uuid.uuid4()

    entry[0:16] = type_guid.bytes_le
    entry[16:32] = unique_guid.bytes_le
    struct.pack_into("<QQQ", entry, 32, 34, 50, 0)
    entry[56:68] = "CYBROT".encode("utf-16-le")

    image[2 * 512:2 * 512 + len(entries)] = entries

    # GPT header
    header = bytearray(512)
    header[:8] = b"EFI PART"
    struct.pack_into("<I", header, 8, 0x00010000)
    struct.pack_into("<I", header, 12, 92)
    struct.pack_into("<Q", header, 24, 1)
    struct.pack_into("<Q", header, 32, 99)
    struct.pack_into("<Q", header, 40, 34)
    struct.pack_into("<Q", header, 48, 90)
    header[56:72] = uuid.uuid4().bytes_le
    struct.pack_into("<Q", header, 72, 2)
    struct.pack_into("<I", header, 80, 128)
    struct.pack_into("<I", header, 84, 128)
    struct.pack_into("<I", header, 88, zlib.crc32(entries) & 0xFFFFFFFF)

    header_crc = zlib.crc32(header[:92]) & 0xFFFFFFFF
    struct.pack_into("<I", header, 16, header_crc)

    image[512:1024] = header
    path.write_bytes(image)


def test_detect_mbr_partition(tmp_path):
    image = tmp_path / "mbr.img"
    make_mbr_image(image)

    result = PartitionTableParser(DiskImageReader(image)).parse()

    assert result.scheme == "MBR"
    assert len(result.partitions) == 1
    assert result.partitions[0].partition_type == "0x83"
    assert result.partitions[0].start_lba == 1
    assert result.partitions[0].size_bytes == 20 * 512


def test_detect_gpt_partition(tmp_path):
    image = tmp_path / "gpt.img"
    make_gpt_image(image)

    result = PartitionTableParser(DiskImageReader(image)).parse()

    assert result.scheme == "GPT"
    assert len(result.partitions) == 1
    assert result.partitions[0].name == "CYBROT"
    assert result.partitions[0].start_lba == 34
    assert result.partitions[0].end_lba == 50


def test_reject_invalid_gpt_header_crc(tmp_path):
    image = tmp_path / "bad_gpt.img"
    make_gpt_image(image)

    data = bytearray(image.read_bytes())
    data[512 + 16] ^= 0xFF
    image.write_bytes(data)

    with pytest.raises(InvalidPartitionTableError, match="header CRC"):
        PartitionTableParser(DiskImageReader(image)).parse()


def test_reject_image_without_mbr_signature(tmp_path):
    image = tmp_path / "invalid.img"
    image.write_bytes(b"\x00" * (100 * 512))

    with pytest.raises(InvalidPartitionTableError, match="signature"):
        PartitionTableParser(DiskImageReader(image)).parse()
