"""Read-only filesystem signature detection."""

from dataclasses import dataclass

from cybrot.disk_forensics.image_reader import (
    DiskImageReader,
    InvalidImageError,
)
from cybrot.disk_forensics.partition_parser import Partition


@dataclass(frozen=True)
class FilesystemResult:
    filesystem: str
    confidence: str
    offset_bytes: int
    details: str


class FilesystemDetector:
    """Identify common filesystem signatures at a partition offset."""

    def __init__(self, reader: DiskImageReader, sector_size: int = 512):
        if isinstance(sector_size, bool) or not isinstance(sector_size, int) or sector_size <= 0:
            raise ValueError("sector_size must be a positive integer")

        self.reader = reader
        self.sector_size = sector_size

    def detect(self, partition: Partition) -> FilesystemResult:
        offset = partition.start_lba * self.sector_size

        # Read only the initial filesystem boot/superblock area.
        data = self.reader.read_at(offset, min(4096, partition.size_bytes))

        if len(data) < 512:
            return FilesystemResult("Unknown", "None", offset, "Partition is too small.")

        # NTFS
        if data[3:11] == b"NTFS    ":
            return FilesystemResult(
                "NTFS", "High", offset, "NTFS OEM identifier found."
            )

        # exFAT
        if data[3:11] == b"EXFAT   ":
            return FilesystemResult(
                "exFAT", "High", offset, "exFAT filesystem identifier found."
            )

        # FAT family: boot sector signature and FAT-specific fields.
        if data[510:512] == b"\x55\xaa":
            fat_label = data[54:62]
            fat32_label = data[82:90]

            if fat32_label == b"FAT32   ":
                return FilesystemResult(
                    "FAT32", "High", offset, "FAT32 boot-sector label found."
                )

            if fat_label in (b"FAT12   ", b"FAT16   "):
                return FilesystemResult(
                    fat_label.decode("ascii").strip(), "High", offset,
                    "FAT12/FAT16 boot-sector label found."
                )

        # Linux ext2/ext3/ext4 superblock magic at byte offset 0x438.
        if len(data) >= 0x43A and data[0x438:0x43A] == b"\x53\xef":
            return FilesystemResult(
                "EXT-family", "High", offset,
                "Linux ext filesystem superblock magic found; exact ext version requires feature analysis."
            )

        # APFS container superblock magic (NXSB) at offset 0x20.
        if len(data) >= 0x24 and data[0x20:0x24] == b"NXSB":
            return FilesystemResult(
                "APFS", "High", offset, "APFS container superblock magic found."
            )

        # HFS+ volume header signature at byte offset 1024.
        if len(data) >= 1026:
            hfs_signature = data[1024:1026]
            if hfs_signature == b"H+":
                return FilesystemResult(
                    "HFS+", "High", offset, "HFS+ volume header signature found."
                )
            if hfs_signature == b"HX":
                return FilesystemResult(
                    "HFSX", "High", offset, "HFSX volume header signature found."
                )

        return FilesystemResult(
            "Unknown", "None", offset,
            "No recognized filesystem signature found at the partition start."
        )

    def detect_all(self, partitions: tuple[Partition, ...]) -> list[FilesystemResult]:
        return [self.detect(partition) for partition in partitions]
