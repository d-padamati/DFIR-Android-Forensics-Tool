"""Built-in evidence inventory add-on."""

from __future__ import annotations

import tkinter as tk
from pathlib import Path
from tkinter import ttk

from cybrot.application.services import EvidenceService


class EvidenceCatalog:
    name = "Evidence Catalog"
    version = "1.0.0"
    description = "Review imported evidence metadata, hash status, duplicates, and source locations."

    def __init__(self) -> None:
        self.evidence_service = EvidenceService()

    def create_page(self, parent: ttk.Frame, context):
        header = ttk.Frame(parent)
        header.pack(fill="x", pady=(0, 12))
        ttk.Label(header, text="Evidence catalog", font=("Segoe UI", 16, "bold")).pack(side="left")
        ttk.Button(header, text="Refresh", command=lambda: refresh()).pack(side="right")
        ttk.Label(parent, text="Evidence is cataloged by reference. Check source paths remain available before examination.",
                  foreground="#64778c").pack(anchor="w", pady=(0, 10))
        columns = ("name", "size", "hash", "status", "duplicate", "source")
        tree = ttk.Treeview(parent, columns=columns, show="headings")
        for column, title, width in [("name", "File", 155), ("size", "Bytes", 85),
                                     ("hash", "SHA-256", 230), ("status", "Hash", 80),
                                     ("duplicate", "Duplicate of", 150), ("source", "Source path", 330)]:
            tree.heading(column, text=title)
            tree.column(column, width=width, anchor="w")
        ybar = ttk.Scrollbar(parent, orient="vertical", command=tree.yview)
        xbar = ttk.Scrollbar(parent, orient="horizontal", command=tree.xview)
        tree.configure(yscrollcommand=ybar.set, xscrollcommand=xbar.set)
        tree.pack(fill="both", expand=True, side="top")
        ybar.place(relx=1.0, rely=0.12, relheight=0.80, anchor="ne")
        xbar.pack(fill="x")
        status = ttk.Label(parent, text="No case open", foreground="#64778c")
        status.pack(anchor="w", pady=(8, 0))

        def refresh():
            for row in tree.get_children():
                tree.delete(row)
            case_dir = context.case_directory()
            if not case_dir:
                status.configure(text="Open or create a case to view its evidence.")
                return
            records = self.evidence_service.list_evidence(case_dir)
            for record in records:
                tree.insert("", "end", values=(record["file_name"], record["file_size"],
                    record["sha256"] or "—", record["hash_status"], record["duplicate_of"] or "—",
                    record["source_path"]))
            status.configure(text=f"{len(records)} evidence item(s)")

        self.refresh = refresh
        refresh()


def create_plugin():
    return EvidenceCatalog()

