"""Create a SHA-256 inventory for recovered forensic evidence."""

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import stat


class RecoveryManifestError(RuntimeError):
    """Raised when a recovery manifest cannot be created safely."""


def _sha256_file(path, chunk_size=1024 * 1024):
    before = path.stat(follow_symlinks=False)

    if not stat.S_ISREG(before.st_mode):
        raise RecoveryManifestError(f"Not a regular file: {path.name}")

    digest = hashlib.sha256()

    with path.open("rb") as stream:
        while chunk := stream.read(chunk_size):
            digest.update(chunk)

    after = path.stat(follow_symlinks=False)

    if (
        before.st_size != after.st_size
        or before.st_mtime_ns != after.st_mtime_ns
        or before.st_ino != after.st_ino
    ):
        raise RecoveryManifestError(
            f"File changed while hashing: {path.name}"
        )

    return digest.hexdigest(), after.st_size


def create_recovery_manifest(
    output_directory,
    source_image_sha256,
    manifest_name="recovery_manifest.json",
):
    """Inventory recovered files and write a JSON manifest."""

    root = Path(output_directory).expanduser()

    if root.is_symlink() or not root.is_dir():
        raise RecoveryManifestError(
            "Recovery output must be an existing, non-symlink directory."
        )

    if (
        not isinstance(source_image_sha256, str)
        or len(source_image_sha256) != 64
        or any(c not in "0123456789abcdefABCDEF"
               for c in source_image_sha256)
    ):
        raise ValueError("A valid 64-character SHA-256 hash is required.")

    if (
        not isinstance(manifest_name, str)
        or not manifest_name
        or Path(manifest_name).name != manifest_name
        or manifest_name in {".", ".."}
    ):
        raise ValueError("Manifest name must be a simple file name.")

    inventory = []

    for path in sorted(root.rglob("*")):
        if path.is_symlink():
            raise RecoveryManifestError(
                f"Symbolic links are not allowed: {path.relative_to(root)}"
            )

        if path.is_dir():
            continue

        if path.name == manifest_name:
            continue

        relative_path = path.relative_to(root).as_posix()
        file_hash, file_size = _sha256_file(path)

        inventory.append({
            "relative_path": relative_path,
            "file_name": path.name,
            "size_bytes": file_size,
            "sha256": file_hash,
        })

    manifest = {
        "manifest_version": "1.0",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_image_sha256": source_image_sha256.lower(),
        "recovered_file_count": len(inventory),
        "files": inventory,
    }

    destination = root / manifest_name
    temporary = root / (manifest_name + ".tmp")

    try:
        with temporary.open("x", encoding="utf-8") as stream:
            json.dump(manifest, stream, indent=2)
            stream.write("\n")

        os.replace(temporary, destination)

    except OSError as exc:
        try:
            temporary.unlink(missing_ok=True)
        except OSError:
            pass

        raise RecoveryManifestError(
            f"Could not write recovery manifest: {exc}"
        ) from exc

    return destination
