
"""Verify the integrity of recovered forensic evidence."""

import hashlib
import hmac
import json
from pathlib import Path


def calculate_sha256(path: Path) -> str:
    digest = hashlib.sha256()

    with path.open("rb") as stream:
        while chunk := stream.read(1024 * 1024):
            digest.update(chunk)

    return digest.hexdigest()


def verify_recovery_manifest(output_directory):
    root = Path(output_directory).expanduser()

    if root.is_symlink() or not root.is_dir():
        raise ValueError("Invalid evidence directory.")

    root = root.resolve()
    manifest_path = root / "recovery_manifest.json"

    if manifest_path.is_symlink():
        raise ValueError("Manifest cannot be a symbolic link.")

    with manifest_path.open("r", encoding="utf-8") as stream:
        manifest = json.load(stream)

    results = {
        "verified": [],
        "modified": [],
        "missing": [],
        "unexpected": [],
        "invalid": [],
    }

    expected_paths = set()

    for entry in manifest["files"]:
        relative = entry["relative_path"]
        relative_path = Path(relative)

        if (
            relative_path.is_absolute()
            or ".." in relative_path.parts
            or relative in expected_paths
        ):
            results["invalid"].append(relative)
            continue

        expected_paths.add(relative)

        candidate = root / relative_path

        if any(
            parent.is_symlink()
            for parent in [candidate, *candidate.parents]
            if parent != root and parent.is_relative_to(root)
        ):
            results["invalid"].append(relative)
            continue

        path = candidate.resolve()

        if not path.is_relative_to(root):
            results["invalid"].append(relative)
            continue

        if not path.exists():
            results["missing"].append(relative)
            continue

        if not path.is_file():
            results["invalid"].append(relative)
            continue

        before = path.stat()
        actual_hash = calculate_sha256(path)
        after = path.stat()

        unchanged = (
            before.st_size == after.st_size
            and before.st_mtime_ns == after.st_mtime_ns
            and before.st_ino == after.st_ino
        )

        if (
            unchanged
            and after.st_size == entry["size_bytes"]
            and hmac.compare_digest(
                actual_hash,
                entry["sha256"].lower(),
            )
        ):
            results["verified"].append(relative)
        else:
            results["modified"].append(relative)

    for path in root.rglob("*"):
        relative = path.relative_to(root).as_posix()

        if path.is_symlink():
            if relative not in results["invalid"]:
                results["invalid"].append(relative)
            continue

        if not path.is_file() or path == manifest_path:
            continue

        if relative not in expected_paths:
            results["unexpected"].append(relative)

    results["integrity_passed"] = not any(
        results[key]
        for key in (
            "modified",
            "missing",
            "unexpected",
            "invalid",
        )
    )

    results["total_verified"] = len(results["verified"])

    return results
