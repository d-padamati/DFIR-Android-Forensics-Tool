
"""Supported signatures for controlled carving tests."""

from dataclasses import dataclass


@dataclass(frozen=True)
class CarvingSignature:
    name: str
    extension: str
    header: bytes
    footer: bytes
    max_size: int


SIGNATURES = (
    CarvingSignature(
        name="Cybrot Synthetic Evidence",
        extension="sample",
        header=b"CYBROT_SAMPLE_START",
        footer=b"CYBROT_SAMPLE_END",
        max_size=1024 * 1024,
    ),
)
