"""Safe, read-only integration with The Sleuth Kit command-line tools."""

from dataclasses import dataclass
from pathlib import Path
import shutil
import subprocess

from cybrot.disk_forensics.recovery_manifest import create_recovery_manifest

from cybrot.disk_forensics.image_reader import (
    DiskImageReader,
    ImageIntegrityError,
    InvalidImageError,
)


class SleuthKitError(RuntimeError):
    """Base exception for Sleuth Kit integration errors."""


class SleuthKitNotFoundError(SleuthKitError):
    """Raised when a required Sleuth Kit executable is unavailable."""


class SleuthKitCommandError(SleuthKitError):
    """Raised when a Sleuth Kit command fails."""


@dataclass(frozen=True)
class SleuthKitResult:
    command: str
    return_code: int
    output: str
    image_sha256: str


class SleuthKitRunner:
    """Run Sleuth Kit against disk images without intentionally modifying them."""

    def __init__(self, timeout=120, executables=None):
        if not isinstance(timeout, (int, float)) or timeout <= 0:
            raise ValueError("Timeout must be a positive number.")

        self.timeout = timeout
        self.executables = executables or {}

    @staticmethod
    def _validate_image(image_path):
        path = Path(image_path).expanduser()

        if path.is_symlink() or not path.exists() or not path.is_file():
            raise InvalidImageError("Image must be an existing regular, non-symlink file.")

        return path.resolve()

    @staticmethod
    def _validate_offset(offset_sectors):
        if (
            isinstance(offset_sectors, bool)
            or not isinstance(offset_sectors, int)
            or offset_sectors < 0
        ):
            raise ValueError("Partition offset must be a non-negative integer.")

    @staticmethod
    def _hash_image(image_path):
        return DiskImageReader(image_path).get_metadata().sha256

    def _executable(self, name):
        configured = self.executables.get(name)

        executable = (
            str(configured)
            if configured
            else shutil.which(name)
        )

        if not executable:
            raise SleuthKitNotFoundError(
                f"{name} was not found. Install The Sleuth Kit and check PATH."
            )

        return executable

    def _run(self, tool, arguments, image_path):
        image = self._validate_image(image_path)
        before_hash = self._hash_image(image)

        command = [self._executable(tool), *map(str, arguments), str(image)]

        try:
            completed = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=self.timeout,
                check=False,
                shell=False,
            )
        except subprocess.TimeoutExpired as exc:
            raise SleuthKitCommandError(
                f"{tool} exceeded the {self.timeout}-second timeout."
            ) from exc
        except OSError as exc:
            raise SleuthKitCommandError(
                f"Could not execute {tool}: {exc}"
            ) from exc

        after_hash = self._hash_image(image)

        if before_hash != after_hash:
            raise ImageIntegrityError(
                "Source image SHA-256 changed during Sleuth Kit analysis."
            )

        if completed.returncode != 0:
            message = completed.stderr.strip() or completed.stdout.strip()
            raise SleuthKitCommandError(
                f"{tool} failed with exit code {completed.returncode}: {message}"
            )

        return SleuthKitResult(
            command=tool,
            return_code=completed.returncode,
            output=completed.stdout,
            image_sha256=after_hash,
        )

    def filesystem_info(self, image_path, offset_sectors=0):
        """Return filesystem structure information for an image or partition."""
        self._validate_offset(offset_sectors)

        return self._run(
            "fsstat",
            ["-o", offset_sectors],
            image_path,
        )

    def list_files(self, image_path, offset_sectors=0, recursive=True):
        """List filesystem entries, including deleted entries reported by TSK."""
        self._validate_offset(offset_sectors)

        arguments = []
        if recursive:
            arguments.append("-r")

        arguments.extend(["-o", offset_sectors])

        return self._run("fls", arguments, image_path)

    def recover_deleted(
        self,
        image_path,
        output_directory,
        offset_sectors=0,
    ):
        """Recover deleted files and create a SHA-256 evidence manifest."""
        self._validate_offset(offset_sectors)

        image = self._validate_image(image_path)
        output_input = Path(output_directory).expanduser()

        if output_input.is_symlink():
            raise ValueError("Recovery destination cannot be a symbolic link.")

        output = output_input.resolve()

        if output == image or image.is_relative_to(output):
            raise ValueError(
                "Recovery destination cannot be the image or a directory "
                "containing the source image."
            )

        if output.exists() and (
            not output.is_dir() or any(output.iterdir())
        ):
            raise ValueError(
                "Recovery destination must be a new or empty directory."
            )

        # Resolve the executable before creating the destination.
        executable = self._executable("tsk_recover")

        output.mkdir(parents=True, exist_ok=True)

        before_hash = self._hash_image(image)

        command = [
            executable,
            "-o",
            str(offset_sectors),
            str(image),
            str(output),
        ]

        try:
            completed = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=self.timeout,
                check=False,
                shell=False,
            )
        except subprocess.TimeoutExpired as exc:
            after_hash = self._hash_image(image)

            if before_hash != after_hash:
                raise ImageIntegrityError(
                    "Source image SHA-256 changed during recovery."
                ) from exc

            raise SleuthKitCommandError(
                f"tsk_recover exceeded the {self.timeout}-second timeout. "
                "Check the recovery directory for partial output."
            ) from exc
        except OSError as exc:
            raise SleuthKitCommandError(
                f"Could not execute tsk_recover: {exc}"
            ) from exc

        after_hash = self._hash_image(image)

        if before_hash != after_hash:
            raise ImageIntegrityError(
                "Source image SHA-256 changed during recovery."
            )

        if completed.returncode != 0:
            message = completed.stderr.strip() or completed.stdout.strip()
            raise SleuthKitCommandError(
                f"tsk_recover failed with exit code "
                f"{completed.returncode}: {message}. "
                "Check the recovery directory for partial output."
            )

        manifest_path = create_recovery_manifest(
            output,
            source_image_sha256=after_hash,
        )

        result_output = (
            completed.stdout.rstrip()
            + f"\nRecovery manifest: {manifest_path}"
        )

        return SleuthKitResult(
            command="tsk_recover",
            return_code=completed.returncode,
            output=result_output,
            image_sha256=after_hash,
        )
