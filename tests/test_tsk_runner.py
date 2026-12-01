import pytest

from cybrot.disk_forensics.tsk_runner import (
    SleuthKitResult,
    SleuthKitRunner,
)


def test_filesystem_info_uses_partition_offset(monkeypatch):
    runner = SleuthKitRunner()
    captured = {}

    def fake_run(tool, arguments, image_path):
        captured["tool"] = tool
        captured["arguments"] = arguments
        captured["image_path"] = image_path
        return SleuthKitResult(tool, 0, "Filesystem information", "a" * 64)

    monkeypatch.setattr(runner, "_run", fake_run)

    result = runner.filesystem_info("sample.raw", offset_sectors=2048)

    assert captured["tool"] == "fsstat"
    assert captured["arguments"] == ["-o", 2048]
    assert result.return_code == 0


def test_list_files_includes_recursive_option(monkeypatch):
    runner = SleuthKitRunner()
    captured = {}

    def fake_run(tool, arguments, image_path):
        captured["tool"] = tool
        captured["arguments"] = arguments
        return SleuthKitResult(tool, 0, "File entries", "a" * 64)

    monkeypatch.setattr(runner, "_run", fake_run)

    runner.list_files("sample.raw", offset_sectors=1)

    assert captured["tool"] == "fls"
    assert captured["arguments"] == ["-r", "-o", 1]


def test_list_files_can_disable_recursive_option(monkeypatch):
    runner = SleuthKitRunner()
    captured = {}

    def fake_run(tool, arguments, image_path):
        captured["arguments"] = arguments
        return SleuthKitResult(tool, 0, "File entries", "a" * 64)

    monkeypatch.setattr(runner, "_run", fake_run)

    runner.list_files("sample.raw", offset_sectors=1, recursive=False)

    assert captured["arguments"] == ["-o", 1]


@pytest.mark.parametrize("offset", [-1, True, 1.5, "10"])
def test_invalid_partition_offset_is_rejected(offset):
    runner = SleuthKitRunner()

    with pytest.raises(ValueError):
        runner.filesystem_info("sample.raw", offset_sectors=offset)


def test_recover_deleted_creates_manifest(tmp_path, monkeypatch):
    from types import SimpleNamespace

    runner = SleuthKitRunner(
        timeout=120,
        executables={"tsk_recover": "/fake/tsk_recover"},
    )

    image = tmp_path / "sample.raw"
    image.write_bytes(b"test disk image")

    output = tmp_path / "recovered"
    captured = {}

    monkeypatch.setattr(
        runner,
        "_hash_image",
        lambda path: "a" * 64,
    )

    def fake_run(command, **kwargs):
        captured["command"] = command
        captured["kwargs"] = kwargs
        return SimpleNamespace(
            returncode=0,
            stdout="Files Recovered: 1",
            stderr="",
        )

    def fake_manifest(directory, source_image_sha256):
        captured["manifest_hash"] = source_image_sha256
        return directory / "recovery_manifest.json"

    monkeypatch.setattr(
        "cybrot.disk_forensics.tsk_runner.subprocess.run",
        fake_run,
    )
    monkeypatch.setattr(
        "cybrot.disk_forensics.tsk_runner.create_recovery_manifest",
        fake_manifest,
    )

    result = runner.recover_deleted(
        image,
        output,
        offset_sectors=1,
    )

    assert result.command == "tsk_recover"
    assert result.return_code == 0
    assert result.image_sha256 == "a" * 64
    assert "Files Recovered: 1" in result.output
    assert "recovery_manifest.json" in result.output
    assert captured["manifest_hash"] == "a" * 64
    assert captured["command"][1:3] == ["-o", "1"]
    assert output.is_dir()


def test_recovery_rejects_nonempty_destination(tmp_path):
    runner = SleuthKitRunner()

    image = tmp_path / "sample.raw"
    image.write_bytes(b"test image")

    output = tmp_path / "recovered"
    output.mkdir()
    (output / "existing.txt").write_text("Do not overwrite")

    with pytest.raises(ValueError, match="new or empty"):
        runner.recover_deleted(image, output)


def test_recovery_rejects_destination_containing_source_image(tmp_path):
    runner = SleuthKitRunner()

    image = tmp_path / "sample.raw"
    image.write_bytes(b"test image")

    with pytest.raises(ValueError, match="containing the source image"):
        runner.recover_deleted(image, tmp_path)
