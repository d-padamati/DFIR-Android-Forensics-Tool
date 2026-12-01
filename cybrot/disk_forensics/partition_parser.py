"""Read-only MBR and GPT partition table parser."""

from dataclasses import dataclass
import struct
import uuid
import zlib

from cybrot.disk_forensics.image_reader import (
    DiskImageReader,
    InvalidImageError,
)


class InvalidPartitionTableError(ValueError):
    """Raised when a partition table is invalid or unsupported."""


@dataclass(frozen=True)
class Partition:
    number: int
    scheme: str
    start_lba: int
    end_lba: int
    size_bytes: int
    partition_type: str
    name: str = ""
    unique_guid: str = ""

    @property
    def size_sectors(self) -> int:
        return self.end_lba - self.start_lba + 1

    @property
    def offset_bytes(self) -> int:
        return self.start_lba * 512


@dataclass(frozen=True)
class PartitionTable:
    scheme: str
    sector_size: int
    partitions: tuple[Partition, ...]


class PartitionTableParser:
    """Parse MBR or GPT metadata without modifying the source image."""

    SECTOR_SIZE = 512
    MBR_PARTITION_OFFSET = 446
    MBR_ENTRY_SIZE = 16
    GPT_HEADER_MIN_SIZE = 92
    MAX_GPT_ENTRIES = 16384
    MAX_GPT_ARRAY_SIZE = 16 * 1024 * 1024

    def __init__(self, reader: DiskImageReader):
        self.reader = reader

    def parse(self) -> PartitionTable:
        metadata = self.reader.get_metadata()
        if metadata.size_bytes < self.SECTOR_SIZE * 2:
            raise InvalidPartitionTableError("Image is too small for partition-table detection.")

        mbr = self.reader.read_at(0, self.SECTOR_SIZE)
        if mbr[510:512] != b"\x55\xaa":
            raise InvalidPartitionTableError("Missing MBR boot signature.")

        entries = [
            mbr[
                self.MBR_PARTITION_OFFSET + i * self.MBR_ENTRY_SIZE:
                self.MBR_PARTITION_OFFSET + (i + 1) * self.MBR_ENTRY_SIZE
            ]
            for i in range(4)
        ]

        # A protective MBR indicates that the actual partition table is GPT.
        if any(entry[4] == 0xEE for entry in entries):
            return self._parse_gpt(metadata.size_bytes)

        return self._parse_mbr(entries, metadata.size_bytes)

    def _parse_mbr(self, entries: list[bytes], image_size: int) -> PartitionTable:
        total_sectors = image_size // self.SECTOR_SIZE
        partitions = []

        for index, entry in enumerate(entries, start=1):
            partition_type = entry[4]
            start_lba, sector_count = struct.unpack_from("<II", entry, 8)

            if partition_type == 0 and start_lba == 0 and sector_count == 0:
                continue

            if partition_type == 0 or sector_count == 0:
                raise InvalidPartitionTableError(
                    f"MBR partition {index} has incomplete metadata."
                )

            end_lba = start_lba + sector_count - 1

            if start_lba < 1 or end_lba >= total_sectors:
                raise InvalidPartitionTableError(
                    f"MBR partition {index} extends outside the image."
                )

            partitions.append(
                Partition(
                    number=index,
                    scheme="MBR",
                    start_lba=start_lba,
                    end_lba=end_lba,
                    size_bytes=sector_count * self.SECTOR_SIZE,
                    partition_type=f"0x{partition_type:02X}",
                )
            )

        return PartitionTable("MBR", self.SECTOR_SIZE, tuple(partitions))

    def _parse_gpt(self, image_size: int) -> PartitionTable:
        total_sectors = image_size // self.SECTOR_SIZE
        header = self.reader.read_at(self.SECTOR_SIZE, self.SECTOR_SIZE)

        if header[:8] != b"EFI PART":
            raise InvalidPartitionTableError(
                "Protective MBR found, but GPT header signature is invalid."
            )

        header_size = struct.unpack_from("<I", header, 12)[0]
        stored_header_crc = struct.unpack_from("<I", header, 16)[0]

        if not self.GPT_HEADER_MIN_SIZE <= header_size <= self.SECTOR_SIZE:
            raise InvalidPartitionTableError("Invalid GPT header size.")

        header_copy = bytearray(header[:header_size])
        header_copy[16:20] = b"\x00" * 4

        if zlib.crc32(header_copy) & 0xFFFFFFFF != stored_header_crc:
            raise InvalidPartitionTableError("GPT header CRC validation failed.")

        current_lba = struct.unpack_from("<Q", header, 24)[0]
        first_usable = struct.unpack_from("<Q", header, 40)[0]
        last_usable = struct.unpack_from("<Q", header, 48)[0]
        entries_lba = struct.unpack_from("<Q", header, 72)[0]
        entry_count = struct.unpack_from("<I", header, 80)[0]
        entry_size = struct.unpack_from("<I", header, 84)[0]
        stored_array_crc = struct.unpack_from("<I", header, 88)[0]

        if current_lba != 1:
            raise InvalidPartitionTableError("Unexpected GPT current-LBA value.")

        if (
            entry_count < 1
            or entry_count > self.MAX_GPT_ENTRIES
            or entry_size < 128
            or entry_size > 4096
            or entry_size % 8 != 0
        ):
            raise InvalidPartitionTableError("Unsupported GPT partition-entry dimensions.")

        array_size = entry_count * entry_size
        if array_size > self.MAX_GPT_ARRAY_SIZE:
            raise InvalidPartitionTableError("GPT partition array exceeds the safety limit.")

        array_offset = entries_lba * self.SECTOR_SIZE
        if array_offset > image_size or array_size > image_size - array_offset:
            raise InvalidPartitionTableError("GPT partition array extends outside the image.")

        if not (2 <= first_usable <= last_usable < total_sectors):
            raise InvalidPartitionTableError("Invalid GPT usable-sector range.")

        if entries_lba <= current_lba or entries_lba >= total_sectors:
            raise InvalidPartitionTableError("Invalid GPT partition-array location.")

        array = self.reader.read_at(array_offset, array_size)

        if zlib.crc32(array) & 0xFFFFFFFF != stored_array_crc:
            raise InvalidPartitionTableError("GPT partition-array CRC validation failed.")

        partitions = []

        for index in range(entry_count):
            entry = array[index * entry_size:(index + 1) * entry_size]
            type_guid_bytes = entry[:16]

            if type_guid_bytes == b"\x00" * 16:
                continue

            unique_guid_bytes = entry[16:32]
            start_lba, end_lba, attributes = struct.unpack_from("<QQQ", entry, 32)

            if (
                start_lba < first_usable
                or end_lba < start_lba
                or end_lba > last_usable
                or end_lba >= total_sectors
            ):
                raise InvalidPartitionTableError(
                    f"GPT partition {index + 1} has an invalid sector range."
                )

            name_bytes = entry[56:128]
            name = name_bytes.decode("utf-16-le", errors="replace").rstrip("\x00")

            partitions.append(
                Partition(
                    number=index + 1,
                    scheme="GPT",
                    start_lba=start_lba,
                    end_lba=end_lba,
                    size_bytes=(end_lba - start_lba + 1) * self.SECTOR_SIZE,
                    partition_type=str(uuid.UUID(bytes_le=type_guid_bytes)),
                    name=name,
                    unique_guid=str(uuid.UUID(bytes_le=unique_guid_bytes)),
                )
            )

        return PartitionTable("GPT", self.SECTOR_SIZE, tuple(partitions))


def parse_partition_table(image_path: str) -> PartitionTable:
    """Convenience function to parse an image from its path."""
    return PartitionTableParser(DiskImageReader(image_path)).parse()
