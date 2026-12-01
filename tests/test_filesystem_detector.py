"""Tests for filesystem signature detection."""

import struct

from cybrot.disk_forensics.image_reader import DiskImageReader
from cybrot.disk_forensics.filesystem_detector import FilesystemDetector
from cybrot.disk_forensics.partition_parser import Partition


def make_partition_image(path, signature, offset=512):
    image = bytearray(4096)
    image[offset:offset + len(signature)] = signature
    path.write_bytes(image)

    return Partition(
        number=1,
        scheme="MBR",
        start_lba=1,
        end_lba=7,
        size_bytes=7 * 512,
        partition_type="0x83",
    )


def test_detect_ntfs(tmp_path):
    image = tmp_path / "ntfs.img"
    partition = make_partition_image(image, b"NTFS    ", offset=515)

    result = FilesystemDetector(DiskImageReader(image)).detect(partition)

    assert result.filesystem == "NTFS"


def test_detect_exfat(tmp_path):
    image = tmp_path / "exfat.img"
    partition = make_partition_image(image, b"EXFAT   ", offset=515)

    result = FilesystemDetector(DiskImageReader(image)).detect(partition)

    assert result.filesystem == "exFAT"


def test_detect_ext_family(tmp_path):
    image = tmp_path / "ext.img"
    content = bytearray(4096)
    content[512 + 0x438:512 + 0x43A] = b"\x53\xef"
    image.write_bytes(content)

    partition = Partition(1, "MBR", 1, 7, 7 * 512, "0x83")
    result = FilesystemDetector(DiskImageReader(image)).detect(partition)

    assert result.filesystem == "EXT-family"


def test_detect_apfs(tmp_path):
    image = tmp_path / "apfs.img"
    partition = make_partition_image(image, b"NXSB", offset=512 + 0x20)

    result = FilesystemDetector(DiskImageReader(image)).detect(partition)

    assert result.filesystem == "APFS"


def test_unknown_filesystem(tmp_path):
    image = tmp_path / "unknown.img"
    image.write_bytes(b"\x00" * 4096)

    partition = Partition(1, "MBR", 1, 7, 7 * 512, "0x83")
    result = FilesystemDetector(DiskImageReader(image)).detect(partition)

    assert result.filesystem == "Unknown"
