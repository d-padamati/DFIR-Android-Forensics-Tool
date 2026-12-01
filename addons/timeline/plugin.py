"""Disk image analysis and recovery add-on."""

import json
import os
from pathlib import Path
import queue
import shutil
import threading
import tkinter as tk
from tkinter import ttk, filedialog

from cybrot.disk_forensics.image_reader import DiskImageReader
from cybrot.disk_forensics.partition_parser import (
    PartitionTableParser,
    InvalidPartitionTableError,
)
from cybrot.disk_forensics.filesystem_detector import FilesystemDetector
from cybrot.disk_forensics.tsk_runner import SleuthKitRunner
from cybrot.disk_forensics.file_carver import FileCarver

class DiskForensics:
    name = "Disk Forensics"
    version = "0.4.1"
    description = (
        "Disk image analysis, filesystem examination, "
        "deleted-file listing and recovery."
    )

    @staticmethod
    def _make_runner():
        executables = {}

        for name in ("fsstat", "fls", "tsk_recover"):
            discovered = shutil.which(name)

            if discovered:
                executables[name] = discovered
                continue

            for directory in (
                Path("/opt/homebrew/bin"),
                Path("/usr/local/bin"),
            ):
                candidate = directory / name

                if candidate.is_file() and os.access(candidate, os.X_OK):
                    executables[name] = str(candidate)
                    break

        return SleuthKitRunner(
            timeout=300,
            executables=executables,
        )

    def create_page(self, parent: ttk.Frame, context):
        ttk.Label(
            parent,
            text="Disk Forensics",
            font=("Segoe UI", 16, "bold"),
        ).pack(anchor="w")

        ttk.Label(
            parent,
            text=(
                "Read-only disk image examination, partition analysis, "
                "filesystem inspection and deleted-file recovery."
            ),
            foreground="#64778c",
            wraplength=1000,
        ).pack(anchor="w", pady=(4, 12))

        selected_path = tk.StringVar(value="")
        offset_value = tk.StringVar(value="0")
        recovery_directory = tk.StringVar(value="")

        image_frame = ttk.LabelFrame(
            parent,
            text="Evidence image",
            padding=8,
        )
        image_frame.pack(fill="x", pady=5)

        ttk.Entry(
            image_frame,
            textvariable=selected_path,
            state="readonly",
        ).pack(side="left", fill="x", expand=True, padx=(0, 8))

        output_frame = ttk.LabelFrame(
            parent,
            text="Forensic examination results",
            padding=8,
        )
        output_frame.pack(fill="both", expand=True, pady=8)

        output = tk.Text(
            output_frame,
            height=18,
            wrap="word",
            font=("Consolas", 10),
            background="#101010",
            foreground="#f2f2f2",
            insertbackground="#39ff14",
            selectbackground="#263326",
            selectforeground="#ffffff",
            highlightbackground="#292929",
            highlightthickness=1,
            relief="flat",
            padx=12, pady=12,
            state="disabled",
        )

        scrollbar = ttk.Scrollbar(
            output_frame,
            orient="vertical",
            command=output.yview,
        )
        output.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        output.pack(side="left", fill="both", expand=True)

        status = ttk.Label(
            parent,
            text="Select a disk image to begin.",
            foreground="#64778c",
        )
        status.pack(anchor="w", pady=4)

        progress = ttk.Progressbar(parent, mode="indeterminate")
        events = queue.Queue()

        def display_result(message):
            output.configure(state="normal")
            output.delete("1.0", "end")
            output.insert("end", str(message))
            output.configure(state="disabled")

        def get_image():
            path = selected_path.get().strip()

            if not path:
                context.notify(
                    "Select an image",
                    "Choose a RAW disk image first.",
                )
                return None

            return path

        def get_offset():
            try:
                offset = int(offset_value.get().strip())
            except ValueError as exc:
                raise ValueError(
                    "Partition offset must be a whole number of sectors."
                ) from exc

            if offset < 0:
                raise ValueError("Partition offset cannot be negative.")

            return offset

        def choose_image():
            path = filedialog.askopenfilename(
                title="Select RAW disk image",
                filetypes=[
                    ("RAW disk images", "*.img *.raw *.dd"),
                    ("All files", "*.*"),
                ],
            )

            if path:
                selected_path.set(path)
                recovery_directory.set("")
                status.configure(text="Image selected. Ready for analysis.")
                display_result("Selected image:\n" + path)

        def choose_recovery_directory():
            path = filedialog.askdirectory(
                title="Select an empty recovery destination",
                mustexist=True,
            )

            if path:
                recovery_directory.set(path)
                status.configure(
                    text="Recovery destination selected. Check that it is empty."
                )
                display_result(
                    "Recovery destination:\n"
                    + path
                    + "\n\nThe destination must be empty."
                )

        def start_job(action, job):
            for button in action_buttons:
                button.configure(state="disabled")

            progress.pack(fill="x", pady=(2, 6), after=status)
            progress.start(12)
            offset_entry.configure(state="disabled")
            status.configure(text=action + " in progress. Please wait...")
            display_result(
                "CYBROT DISK FORENSICS\n"
                "=====================\n\n"
                + action
                + " in progress...\n"
                "The source image is being processed in the background.\n"
            )

            def worker():
                try:
                    result = job()
                    events.put(("success", action, result))
                except Exception as exc:
                    events.put(("error", action, str(exc)))

            threading.Thread(target=worker, daemon=True).start()

        def analyze_image_job(path):
            lines = [
                "CYBROT DISK FORENSICS",
                "=====================",
                "",
                "IMAGE METADATA",
                "--------------",
            ]

            reader = DiskImageReader(path)
            metadata = reader.get_metadata()

            lines.extend([
                f"Image: {metadata.path}",
                f"Size: {metadata.size_bytes:,} bytes",
                f"Size: {metadata.size_bytes / (1024 ** 2):.2f} MiB",
                f"SHA-256: {metadata.sha256}",
                "Access mode: Read-only",
                "",
                "PARTITION ANALYSIS",
                "------------------",
            ])

            try:
                table = PartitionTableParser(reader).parse()

                lines.extend([
                    f"Partition scheme: {table.scheme}",
                    f"Logical sector size: {table.sector_size} bytes",
                    f"Detected partitions: {len(table.partitions)}",
                    "",
                ])

                if not table.partitions:
                    lines.append("No populated partitions found.")

                detector = FilesystemDetector(
                    reader,
                    sector_size=table.sector_size,
                )

                for partition in table.partitions:
                    lines.extend([
                        f"PARTITION {partition.number}",
                        "----------------",
                        f"Scheme: {partition.scheme}",
                        f"Partition type: {partition.partition_type}",
                        f"Start sector: {partition.start_lba}",
                        f"End sector: {partition.end_lba}",
                        f"Size: {partition.size_bytes:,} bytes",
                        f"Offset: {partition.offset_bytes:,} bytes",
                    ])

                    if partition.name:
                        lines.append(f"Name: {partition.name}")

                    if partition.unique_guid:
                        lines.append(
                            f"Unique GUID: {partition.unique_guid}"
                        )

                    try:
                        fs = detector.detect(partition)
                        lines.extend([
                            f"Filesystem: {fs.filesystem}",
                            f"Confidence: {fs.confidence}",
                            f"Details: {fs.details}",
                        ])
                    except Exception as exc:
                        lines.append(f"Filesystem analysis error: {exc}")

                    lines.append("")

            except InvalidPartitionTableError as exc:
                lines.extend([
                    "Partition table could not be identified or validated.",
                    f"Details: {exc}",
                    "",
                ])

            lines.extend([
                "EXAMINATION NOTES",
                "-----------------",
                "Source image opened in read-only mode.",
                "Filesystem identification uses preliminary signatures.",
                "No source-image modifications were requested.",
            ])

            return "\n".join(lines)

        def analyze_image():
            path = get_image()
            if path is None:
                return

            start_job(
                "Image analysis",
                lambda: analyze_image_job(path),
            )

        def filesystem_info():
            path = get_image()
            if path is None:
                return

            try:
                offset = get_offset()
            except ValueError as exc:
                context.notify("Invalid partition offset", str(exc))
                return

            def job():
                result = self._make_runner().filesystem_info(
                    path,
                    offset_sectors=offset,
                )
                return (
                    "FILESYSTEM DETAILS (fsstat)\n"
                    "============================\n\n"
                    f"Partition offset: {offset} sectors\n"
                    f"Source SHA-256: {result.image_sha256}\n\n"
                    + result.output
                )

            start_job("Filesystem analysis", job)

        def list_files():
            path = get_image()
            if path is None:
                return

            try:
                offset = get_offset()
            except ValueError as exc:
                context.notify("Invalid partition offset", str(exc))
                return

            def job():
                result = self._make_runner().list_files(
                    path,
                    offset_sectors=offset,
                    recursive=True,
                )
                return (
                    "FILE LISTING (fls)\n"
                    "==================\n\n"
                    f"Partition offset: {offset} sectors\n"
                    f"Source SHA-256: {result.image_sha256}\n\n"
                    "Deleted entries are marked by Sleuth Kit output.\n\n"
                    + result.output
                )

            start_job("File listing", job)

        def recover_deleted():
            path = get_image()
            if path is None:
                return

            destination = recovery_directory.get().strip()

            if not destination:
                context.notify(
                    "Select recovery destination",
                    "Choose an empty recovery directory first.",
                )
                return

            try:
                offset = get_offset()
            except ValueError as exc:
                context.notify("Invalid partition offset", str(exc))
                return

            def job():
                result = self._make_runner().recover_deleted(
                    path,
                    destination,
                    offset_sectors=offset,
                )
                return (
                    "DELETED-FILE RECOVERY\n"
                    "=====================\n\n"
                    f"Recovery destination: {destination}\n"
                    f"Partition offset: {offset} sectors\n"
                    f"Source SHA-256: {result.image_sha256}\n\n"
                    + result.output
                )

            start_job("Deleted-file recovery", job)

        def carve_files():

            path = get_image()

            if path is None:
                return

            destination = recovery_directory.get().strip()

            if not destination:
                context.notify(
                    "Select destination",
                    "Choose an empty recovery directory.",
                )
                return

            def job():

                result = FileCarver(path).carve(
                    destination
                )

                lines = [
                    "SYNTHETIC FILE CARVING",
                    "======================",
                    "",
                    f"Source SHA-256: {result.source_sha256}",
                    f"Recovered samples: {len(result.recovered_files)}",
                    f"Manifest: {result.manifest_path}",
                    "",
                ]

                for item in result.recovered_files:

                    lines.extend([
                        f"File: {item.file_name}",
                        f"Type: {item.file_type}",
                        f"Byte offset: {item.offset}",
                        f"Size: {item.size_bytes} bytes",
                        f"SHA-256: {item.sha256}",
                        "",
                    ])

                return "\n".join(lines)

            start_job("Synthetic file carving", job)


        def view_manifest():
            destination = recovery_directory.get().strip()

            if not destination:
                context.notify(
                    "No recovery directory",
                    "Select the directory containing the recovery manifest.",
                )
                return

            manifest_path = Path(destination) / "recovery_manifest.json"

            try:
                manifest = json.loads(
                    manifest_path.read_text(encoding="utf-8")
                )
            except FileNotFoundError:
                context.notify(
                    "Manifest not found",
                    "Complete recovery or synthetic carving first.",
                )
                return
            except (OSError, json.JSONDecodeError) as exc:
                context.notify("Manifest error", str(exc))
                return

            display_result(
                "RECOVERY MANIFEST\n"
                "=================\n\n"
                + json.dumps(manifest, indent=2)
            )
            status.configure(text="Recovery manifest loaded.")

        def poll_events():
            try:
                while True:
                    event, action, result = events.get_nowait()
                    progress.stop()
                    progress.pack_forget()
                    offset_entry.configure(state="normal")

                    for button in action_buttons:
                        button.configure(state="normal")

                    if event == "success":
                        display_result(result)
                        status.configure(text=action + " completed.")
                    else:
                        display_result(
                            action.upper()
                            + " FAILED\n"
                            + "=" * (len(action) + 7)
                            + "\n\n"
                            + result
                        )
                        status.configure(text=action + " failed.")

            except queue.Empty:
                pass

            try:
                if parent.winfo_exists():
                    parent.after(100, poll_events)
            except tk.TclError:
                pass

        controls = ttk.Frame(parent)
        controls.pack(fill="x", anchor="w", pady=6)

        choose_button = ttk.Button(
            image_frame,
            text="Choose disk image",
            command=choose_image,
        )
        choose_button.pack(side="right")

        offset_frame = ttk.Frame(parent)
        offset_frame.pack(fill="x", anchor="w", pady=4)

        ttk.Label(
            offset_frame,
            text="Partition offset (sectors):",
        ).pack(side="left")

        offset_entry = ttk.Entry(
            offset_frame,
            textvariable=offset_value,
            width=12,
        )
        offset_entry.pack(side="left", padx=8)

        ttk.Label(
            offset_frame,
            text="Use 0 for a whole image; enter the partition start sector for a partition.",
            foreground="#64778c",
        ).pack(side="left")

        analyze_button = ttk.Button(
            controls,
            text="Analyze image",
            command=analyze_image,
        )
        analyze_button.pack(side="left", padx=(0, 6))

        filesystem_button = ttk.Button(
            controls,
            text="Filesystem details",
            command=filesystem_info,
        )
        filesystem_button.pack(side="left", padx=6)

        listing_button = ttk.Button(
            controls,
            text="List files",
            command=list_files,
        )
        listing_button.pack(side="left", padx=6)

        recovery_frame = ttk.LabelFrame(
            parent,
            text="Recovery and file carving",
            padding=8,
        )
        recovery_frame.pack(fill="x", pady=6)

        ttk.Entry(
            recovery_frame,
            textvariable=recovery_directory,
            state="readonly",
        ).pack(fill="x", expand=True)

        recovery_buttons = ttk.Frame(recovery_frame)
        recovery_buttons.pack(fill="x", pady=(8, 0))

        destination_button = ttk.Button(
            recovery_buttons,
            text="Choose empty folder",
            command=choose_recovery_directory,
        )
        destination_button.pack(side="left", padx=4)

        recover_button = ttk.Button(
            recovery_buttons,
            text="Recover deleted files",
            command=recover_deleted,
        )
        recover_button.pack(side="left", padx=4)

        manifest_button = ttk.Button(
            recovery_buttons,
            text="View manifest",
            command=view_manifest,
        )
        manifest_button.pack(side="left", padx=4)

        carve_button = ttk.Button(
            recovery_buttons, text="Carve samples", command=carve_files,
        )
        carve_button.pack(side="left", padx=4)

        action_buttons = [
            choose_button,
            analyze_button,
            filesystem_button,
            listing_button,
            destination_button,
            recover_button,
            manifest_button,
            carve_button,
        ]

        parent.after(100, poll_events)


def create_plugin():
    return DiskForensics()
