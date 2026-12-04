
"""File Inspector GUI add-on."""

import json
import queue
import threading
import tkinter as tk

from pathlib import Path
from tkinter import ttk, simpledialog

from cybrot.application.services import EvidenceService
from cybrot.application.services.file_inspector_service import (
    FileInspectorService,
)


class FileInspectorPlugin:

    name = "File Inspector"
    version = "1.0.0"
    description = (
        "File metadata, hexadecimal inspection, "
        "signature identification and integrity verification."
    )

    def __init__(self):

        self.evidence_service = EvidenceService()
        self.inspector = FileInspectorService()

    def create_page(self, parent, context):

        records = {}
        events = queue.Queue()
        buttons = []
        generation = 0
        busy = False

        ttk.Label(
            parent,
            text="File Inspector",
            font=("Segoe UI", 16, "bold"),
        ).pack(anchor="w")

        ttk.Label(
            parent,
            text="Read-only examination of imported evidence.",
        ).pack(anchor="w", pady=(4, 12))

        selector = ttk.Frame(parent)
        selector.pack(fill="x", pady=(0, 8))

        ttk.Label(
            selector,
            text="Evidence:",
        ).pack(side="left")

        evidence_box = ttk.Combobox(
            selector,
            state="readonly",
            width=1,
        )

        evidence_box.pack(
            side="left",
            fill="x",
            expand=True,
            padx=8,
        )

        toolbar = ttk.Frame(parent)
        toolbar.pack(fill="x", pady=8)

        status = ttk.Label(
            parent,
            text="Select an evidence file.",
        )

        status.pack(anchor="w", pady=4)

        progress = ttk.Progressbar(
            parent,
            mode="indeterminate",
        )

        holder = ttk.Frame(parent)
        holder.pack(fill="both", expand=True)

        output = tk.Text(
            holder,
            background="#101010",
            foreground="#f2f2f2",
            insertbackground="#39ff14",
            selectbackground="#285d28",
            font=("Consolas", 10),
            wrap="none",
            width=1,
            height=5,
            relief="flat",
            padx=12,
            pady=12,
            state="disabled",
        )

        ybar = ttk.Scrollbar(
            holder,
            orient="vertical",
            command=output.yview,
        )

        xbar = ttk.Scrollbar(
            holder,
            orient="horizontal",
            command=output.xview,
        )

        output.configure(
            yscrollcommand=ybar.set,
            xscrollcommand=xbar.set,
        )

        output.grid(row=0, column=0, sticky="nsew")
        ybar.grid(row=0, column=1, sticky="ns")
        xbar.grid(row=1, column=0, sticky="ew")

        holder.rowconfigure(0, weight=1)
        holder.columnconfigure(0, weight=1)

        def display(result):

            if not isinstance(result, str):
                result = json.dumps(
                    result,
                    indent=2,
                    ensure_ascii=False,
                    default=str,
                )

            output.configure(state="normal")
            output.delete("1.0", "end")
            output.insert("1.0", result)
            output.configure(state="disabled")

        def selected_path():

            record = records.get(evidence_box.get())

            if not record or not context.case_directory():
                raise ValueError(
                    "Select imported evidence first."
                )

            return Path(record["source_path"])

        def set_busy(value):

            nonlocal busy
            busy = value

            for button in buttons:
                button.configure(
                    state="disabled" if value else "normal"
                )

            evidence_box.configure(
                state="disabled" if value else "readonly"
            )

            if value:
                progress.pack(
                    fill="x",
                    before=holder,
                    pady=5,
                )
                progress.start(12)
            else:
                progress.stop()
                progress.pack_forget()

        def start_job(title, operation):

            if busy:
                return

            try:
                path = selected_path()
            except Exception as exc:
                context.notify(title, str(exc))
                return

            job_generation = generation

            set_busy(True)
            status.configure(text=f"{title} running...")

            def worker():

                try:
                    result = operation(path)

                    events.put((
                        job_generation,
                        title,
                        result,
                        None,
                    ))

                except Exception as exc:

                    events.put((
                        job_generation,
                        title,
                        None,
                        str(exc),
                    ))

            threading.Thread(
                target=worker,
                daemon=True,
            ).start()

        def poll_events():

            if not parent.winfo_exists():
                return

            try:

                while True:

                    token, title, result, error = (
                        events.get_nowait()
                    )

                    set_busy(False)

                    if token != generation:
                        continue

                    if error:

                        status.configure(
                            text=f"{title} failed."
                        )

                        context.notify(title, error)

                    else:

                        display(result)

                        status.configure(
                            text=(
                                f"{title} completed "
                                "| Read-only"
                            )
                        )

            except queue.Empty:
                pass

            parent.after(100, poll_events)

        def file_info():

            start_job(
                "File Information",
                self.inspector.get_metadata,
            )

        def identify_type():

            start_job(
                "File Type Identification",
                self.inspector.identify_type,
            )

        def hex_view():

            offset = simpledialog.askinteger(
                "Hex Viewer",
                "Enter byte offset:",
                initialvalue=0,
                minvalue=0,
                parent=parent,
            )

            if offset is None:
                return

            start_job(
                "Hex Preview",
                lambda path: self.inspector.preview_hex(
                    path,
                    offset,
                    512,
                ),
            )

        def calculate_hash():

            start_job(
                "SHA-256",
                lambda path: {
                    "sha256": self.inspector.calculate_hash(
                        path
                    )
                },
            )

        def verify_integrity():

            expected = simpledialog.askstring(
                "Verify Integrity",
                "Enter the trusted SHA-256 hash:",
                parent=parent,
            )

            if expected is None:
                return

            start_job(
                "Integrity Verification",
                lambda path: self.inspector.verify_integrity(
                    path,
                    expected,
                ),
            )

        def refresh():

            nonlocal generation
            generation += 1

            records.clear()
            evidence_box.set("")
            evidence_box["values"] = ()

            display("")

            case_dir = context.case_directory()

            if not case_dir:

                status.configure(
                    text="Open a case first."
                )

                return

            try:

                evidence = (
                    self.evidence_service.list_evidence(
                        case_dir
                    )
                )

                for record in evidence:

                    label = (
                        f"{record['file_name']} | "
                        f"{record['evidence_id']}"
                    )

                    records[label] = record

                evidence_box["values"] = list(records)

                if records:
                    evidence_box.current(0)

                status.configure(
                    text=f"{len(records)} evidence file(s)."
                )

            except Exception as exc:

                status.configure(
                    text=f"Evidence loading failed: {exc}"
                )

        actions = [
            ("Refresh", refresh),
            ("File Info", file_info),
            ("Identify Type", identify_type),
            ("Hex View", hex_view),
            ("SHA-256", calculate_hash),
            ("Verify Integrity", verify_integrity),
        ]

        for index, (label, command) in enumerate(actions):

            button = ttk.Button(
                toolbar,
                text=label,
                command=command,
            )

            button.grid(
                row=index // 3,
                column=index % 3,
                sticky="ew",
                padx=3,
                pady=3,
            )

            buttons.append(button)

        for column in range(3):
            toolbar.columnconfigure(column, weight=1)

        self.refresh = refresh

        refresh()
        parent.after(100, poll_events)


def create_plugin():
    return FileInspectorPlugin()
