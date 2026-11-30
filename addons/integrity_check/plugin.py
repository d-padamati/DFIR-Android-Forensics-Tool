"""Evidence hash verification add-on."""

import queue
import threading
import tkinter as tk
from pathlib import Path
from tkinter import ttk

from cybrot.application.services import EvidenceService, IntegrityService


class IntegrityCheck:
    name = "Integrity Check"
    version = "1.0.0"
    description = "Recalculate evidence hashes and record a comparison in the case audit log."

    def __init__(self) -> None:
        self.evidence_service = EvidenceService()
        self.integrity_service = IntegrityService()

    def create_page(self, parent: ttk.Frame, context):
        ttk.Label(parent, text="Evidence integrity", font=("Segoe UI", 16, "bold")).pack(anchor="w")
        ttk.Label(parent, text="Select an item to rehash its current source file and compare it with the import hash.",
                  foreground="#64778c").pack(anchor="w", pady=(4, 12))
        columns = ("name", "expected", "source")
        tree = ttk.Treeview(parent, columns=columns, show="headings", selectmode="browse")
        for column, title, width in [("name", "File", 180), ("expected", "Import SHA-256", 260), ("source", "Source path", 520)]:
            tree.heading(column, text=title)
            tree.column(column, width=width, anchor="w")
        tree.pack(fill="both", expand=True)
        status = ttk.Label(parent, text="No case open", foreground="#64778c")
        status.pack(anchor="w", pady=(8, 0))
        controls = ttk.Frame(parent)
        controls.pack(fill="x", pady=(10, 0))
        verify_button = ttk.Button(controls, text="Verify selected file")
        verify_button.pack(side="left")

        def refresh():
            for row in tree.get_children():
                tree.delete(row)
            case_dir = context.case_directory()
            if not case_dir:
                status.configure(text="Open or create a case to verify evidence.")
                return
            for record in self.evidence_service.list_evidence(case_dir):
                tree.insert("", "end", iid=record["evidence_id"], values=(
                    record["file_name"], record["sha256"] or "No baseline hash", record["source_path"]))
            status.configure(text="Ready")

        def verify_selected():
            selection = tree.selection()
            case_dir = context.case_directory()
            case = context.get_case()
            if not case_dir or not case:
                context.notify("No case open", "Open a case before checking evidence.")
                return
            if not selection:
                context.notify("Select evidence", "Choose an evidence row first.")
                return
            evidence_id = selection[0]
            verify_button.configure(state="disabled")
            status.configure(text="Hashing source file…")
            result_queue = queue.Queue()

            def worker():
                try:
                    result_queue.put((True, self.integrity_service.verify(case_dir, evidence_id, case["examiner"])))
                except Exception as exc:
                    result_queue.put((False, exc))

            threading.Thread(target=worker, daemon=True).start()

            def poll():
                try:
                    succeeded, result = result_queue.get_nowait()
                except queue.Empty:
                    parent.after(100, poll)
                    return
                verify_button.configure(state="normal")
                if succeeded:
                    context.refresh_case()
                    status.configure(text=f"{result['status']}  |  Checked {result['checked_at']}")
                else:
                    status.configure(text="Check failed")
                    context.notify("Integrity check failed", str(result))

            parent.after(100, poll)

        verify_button.configure(command=verify_selected)
        self.refresh = refresh
        refresh()


def create_plugin():
    return IntegrityCheck()

