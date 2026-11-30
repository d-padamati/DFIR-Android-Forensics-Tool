"""Read-only analysis of supported Android SQLite artifact databases."""

import json
import queue
import threading
import tkinter as tk
from tkinter import ttk

from cybrot.application.services import AnalysisService, EvidenceService


class AndroidAnalysis:
    name = "Android Analysis"
    version = "1.0.0"
    description = "Extract supported SMS, call, contact, and Chrome history records from Android SQLite databases."

    def __init__(self) -> None:
        self.analysis_service = AnalysisService()
        self.evidence_service = EvidenceService()

    def create_page(self, parent: ttk.Frame, context):
        ttk.Label(parent, text="Android artifact analysis", font=("Segoe UI", 16, "bold")).pack(anchor="w")
        ttk.Label(parent,
                  text="Analyzes recognized Android SMS, call log, contacts, and Chrome History SQLite layouts in read-only mode. Source hashes are checked before and after parsing.",
                  foreground="#64778c", wraplength=980).pack(anchor="w", pady=(4, 12))
        upper = ttk.Frame(parent)
        upper.pack(fill="both", expand=True)
        evidence_frame = ttk.LabelFrame(upper, text="Evidence files", padding=8)
        evidence_frame.pack(side="left", fill="both", expand=True, padx=(0, 8))
        evidence = ttk.Treeview(evidence_frame, columns=("name", "size", "hash"), show="headings", selectmode="browse", height=8)
        for col, title, width in [("name", "File", 210), ("size", "Bytes", 90), ("hash", "Import hash", 180)]:
            evidence.heading(col, text=title)
            evidence.column(col, width=width, anchor="w")
        evidence.pack(fill="both", expand=True)
        control = ttk.Frame(evidence_frame)
        control.pack(fill="x", pady=(8, 0))
        analyze_button = ttk.Button(control, text="Analyze selected database")
        analyze_button.pack(side="left")
        status = ttk.Label(control, text="No case open", foreground="#64778c")
        status.pack(side="left", padx=10)

        result_frame = ttk.LabelFrame(upper, text="Parsed records", padding=8)
        result_frame.pack(side="right", fill="both", expand=True, padx=(8, 0))
        results = ttk.Treeview(result_frame, columns=("type", "time", "title", "source"), show="headings", height=8)
        for col, title, width in [("type", "Type", 100), ("time", "Event time (UTC)", 150),
                                  ("title", "Record", 250), ("source", "Source row", 150)]:
            results.heading(col, text=title)
            results.column(col, width=width, anchor="w")
        results.pack(fill="both", expand=True)
        details = tk.Text(parent, height=7, wrap="word", font=("Consolas", 9), state="disabled")
        details.pack(fill="x", pady=(10, 0))

        def refresh():
            for table in (evidence, results):
                for item in table.get_children():
                    table.delete(item)
            case_dir = context.case_directory()
            if not case_dir:
                status.configure(text="Open a case first")
                details.configure(state="normal")
                details.delete("1.0", "end")
                details.insert("1.0", "No case open.")
                details.configure(state="disabled")
                return
            for item in self.evidence_service.list_evidence(case_dir):
                evidence.insert("", "end", iid=item["evidence_id"], values=(
                    item["file_name"], item["file_size"], item["sha256"] or "No hash"))
            artifacts = self.analysis_service.list_artifacts(case_dir)
            for item in artifacts:
                results.insert("", "end", iid=item["artifact_id"], values=(
                    item["artifact_type"], item["event_time"] or "—", item["title"],
                    item["source_locator"]))
            status.configure(text=f"{len(artifacts)} record(s)")

        def selection_changed(_event=None):
            selection = results.selection()
            if not selection:
                return
            case_dir = context.case_directory()
            if not case_dir:
                return
            item = next((item for item in self.analysis_service.list_artifacts(case_dir)
                         if item["artifact_id"] == selection[0]), None)
            if not item:
                return
            display = {"type": item["artifact_type"], "time_utc": item["event_time"],
                       "evidence": item["file_name"], "source": item["source_path"],
                       "record_locator": item["source_locator"], "parser": f"{item['parser_id']} {item['parser_version']}",
                       "fields": item["details"]}
            details.configure(state="normal")
            details.delete("1.0", "end")
            details.insert("1.0", json.dumps(display, indent=2, ensure_ascii=False, default=str))
            details.configure(state="disabled")

        results.bind("<<TreeviewSelect>>", selection_changed)

        def analyze_selected():
            selection = evidence.selection()
            case_dir, case = context.case_directory(), context.get_case()
            if not selection or not case_dir or not case:
                context.notify("Select evidence", "Choose a database file in an open case first.")
                return
            evidence_id = selection[0]
            analyze_button.configure(state="disabled")
            status.configure(text="Analyzing read-only database…")
            result_queue = queue.Queue()

            def worker():
                try:
                    result_queue.put((True, self.analysis_service.analyze(case_dir, evidence_id, case["examiner"])))
                except Exception as exc:
                    result_queue.put((False, exc))

            threading.Thread(target=worker, daemon=True).start()

            def poll():
                try:
                    succeeded, result = result_queue.get_nowait()
                except queue.Empty:
                    parent.after(100, poll)
                    return
                analyze_button.configure(state="normal")
                if succeeded:
                    status.configure(text=f"Parsed {result['record_count']} record(s)")
                    refresh()
                    context.refresh_case()
                else:
                    status.configure(text="Analysis did not produce results")
                    context.notify("Analysis could not be completed", str(result))

            parent.after(100, poll)

        analyze_button.configure(command=analyze_selected)
        self.refresh = refresh
        refresh()


def create_plugin():
    return AndroidAnalysis()

