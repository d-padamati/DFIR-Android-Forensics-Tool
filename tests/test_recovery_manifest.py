import hashlib
import json

import pytest

from cybrot.disk_forensics.recovery_manifest import (
    RecoveryManifestError,
    create_recovery_manifest,
)


SOURCE_HASH = "a" * 64


def test_manifest_records_file_hash_and_size(tmp_path):
    evidence = tmp_path / "recovered.txt"
    content = b"CYBROT forensic recovery test"
    evidence.write_bytes(content)

    manifest_path = create_recovery_manifest(tmp_path, SOURCE_HASH)
    manifest = json.loads(manifest_path.read_text())

    assert manifest["recovered_file_count"] == 1
    assert manifest["source_image_sha256"] == SOURCE_HASH
    assert manifest["files"][0]["file_name"] == "recovered.txt"
    assert manifest["files"][0]["size_bytes"] == len(content)
    assert manifest["files"][0]["sha256"] == hashlib.sha256(content).hexdigest()


def test_manifest_records_nested_files(tmp_path):
    folder = tmp_path / "Evidence"
    folder.mkdir()
    (folder / "deleted.txt").write_text("recovered evidence")

    manifest_path = create_recovery_manifest(tmp_path, SOURCE_HASH)
    manifest = json.loads(manifest_path.read_text())

    assert manifest["recovered_file_count"] == 1
    assert manifest["files"][0]["relative_path"] == "Evidence/deleted.txt"


def test_manifest_supports_empty_directory(tmp_path):
    manifest_path = create_recovery_manifest(tmp_path, SOURCE_HASH)
    manifest = json.loads(manifest_path.read_text())

    assert manifest["recovered_file_count"] == 0
    assert manifest["files"] == []


def test_manifest_rejects_invalid_source_hash(tmp_path):
    with pytest.raises(ValueError):
        create_recovery_manifest(tmp_path, "invalid-hash")


def test_manifest_rejects_symlink(tmp_path):
    target = tmp_path / "target.txt"
    target.write_text("evidence")

    link = tmp_path / "link.txt"
    try:
        link.symlink_to(target)
    except OSError:
        pytest.skip("Symlinks are not supported in this environment.")

    with pytest.raises(RecoveryManifestError):
        create_recovery_manifest(tmp_path, SOURCE_HASH)


def test_manifest_does_not_include_itself(tmp_path):
    (tmp_path / "evidence.txt").write_text("sample")
    manifest_path = create_recovery_manifest(tmp_path, SOURCE_HASH)

    manifest = json.loads(manifest_path.read_text())

    assert manifest["recovered_file_count"] == 1
    assert all(
        item["file_name"] != manifest_path.name
        for item in manifest["files"]
    )
