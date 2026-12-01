
"""Read-only SQLite evidence browser add-on."""

import json
import queue
import threading
import tkinter as tk

from pathlib import Path
from tkinter import ttk

from cybrot.application.services import (
    AuditService,
    EvidenceService,
    SQLiteViewService,
)


class SQLiteViewer:
    name = "SQLite Viewer"
    version = "1.2.0"
    description = (
        "Read-only SQLite inspection, schema analysis, "
        "database statistics and integrity verification."
    )

    def __init__(self):
        self.evidence_service = EvidenceService()
        self.audit_service = AuditService()
        self.sqlite_service = SQLiteViewService()

    def create_page(self, parent: ttk.Frame, context):

        ttk.Label(
            parent,
            text="SQLite evidence viewer",
            font=("Segoe UI", 16, "bold"),
        ).pack(anchor="w")

        ttk.Label(
            parent,
            text=(
                "Read-only database inspection. "
                "Each table preview is limited to 200 rows."
            ),
            foreground="#64778c",
        ).pack(anchor="w", pady=(4, 10))

        toolbar = ttk.Frame(parent)
        toolbar.pack(fill="x", pady=(0, 8))

        ttk.Label(
            toolbar,
            text="Evidence file:",
        ).pack(side="left")

        evidence_box = ttk.Combobox(
            toolbar,
            state="readonly",
            width=46,
        )
        evidence_box.pack(side="left", padx=8)

        ttk.Label(
            toolbar,
            text="Table:",
        ).pack(side="left")

        table_box = ttk.Combobox(
            toolbar,
            state="readonly",
            width=32,
        )
        table_box.pack(side="left", padx=8)

        tools = ttk.Frame(parent)
        tools.pack(fill="x", pady=(0, 8))

        status = ttk.Label(
            parent,
            text="No case open",
            foreground="#64778c",
        )
        status.pack(anchor="w", pady=(0, 8))

        grid_holder = ttk.Frame(parent)
        grid_holder.pack(fill="both", expand=True)

        evidence_records = {}

        def clear_grid():
            for widget in grid_holder.winfo_children():
                widget.destroy()

        def selected_record():
            record = evidence_records.get(
                evidence_box.get()
            )

            if not record or not context.case_directory():
                raise ValueError(
                    "Select an imported SQLite database first."
                )

            return record

        def audit(action, details):
            case_dir = context.case_directory()
            case = context.get_case()

            if case_dir and case:
                self.audit_service.record_event(
                    case_dir,
                    case["examiner"],
                    action,
                    details,
                )

        def show_result(title, result):

            window = tk.Toplevel(parent)
            window.title(title)
            window.geometry("750x520")

            frame = ttk.Frame(window, padding=12)
            frame.pack(fill="both", expand=True)

            ttk.Label(
                frame,
                text=title,
                font=("Segoe UI", 15, "bold"),
            ).pack(anchor="w", pady=(0, 10))

            holder = ttk.Frame(frame)
            holder.pack(fill="both", expand=True)

            text = tk.Text(
                holder,
                wrap="word",
                background="#101010",
                foreground="#f2f2f2",
                selectbackground="#263326",
                font=("Consolas", 10),
            )

            scrollbar = ttk.Scrollbar(
                holder,
                orient="vertical",
                command=text.yview,
            )

            text.configure(
                yscrollcommand=scrollbar.set
            )

            scrollbar.pack(side="right", fill="y")
            text.pack(
                side="left",
                fill="both",
                expand=True,
            )

            text.insert(
                "1.0",
                json.dumps(
                    result,
                    indent=2,
                    ensure_ascii=False,
                    default=str,
                ),
            )

            text.configure(state="disabled")

            ttk.Button(
                frame,
                text="Close",
                command=window.destroy,
            ).pack(anchor="e", pady=(8, 0))

        def draw_rows():

            clear_grid()

            try:
                record = selected_record()
                table = table_box.get()

                if not table:
                    return

                columns, rows = (
                    self.sqlite_service.preview_table(
                        Path(record["source_path"]),
                        table,
                        limit=200,
                    )
                )

                audit(
                    "raw_database_viewed",
                    {
                        "evidence_id": record["evidence_id"],
                        "table": table,
                        "rows_shown": len(rows),
                    },
                )

                col_ids = [
                    f"c{index}"
                    for index in range(len(columns))
                ]

                tree = ttk.Treeview(
                    grid_holder,
                    columns=col_ids,
                    show="headings",
                )

                for identifier, title in zip(
                    col_ids, columns
                ):
                    tree.heading(identifier, text=title)

                    tree.column(
                        identifier,
                        width=max(
                            120,
                            min(260, len(title) * 10),
                        ),
                        anchor="w",
                    )

                ybar = ttk.Scrollbar(
                    grid_holder,
                    orient="vertical",
                    command=tree.yview,
                )

                xbar = ttk.Scrollbar(
                    grid_holder,
                    orient="horizontal",
                    command=tree.xview,
                )

                tree.configure(
                    yscrollcommand=ybar.set,
                    xscrollcommand=xbar.set,
                )

                tree.grid(
                    row=0,
                    column=0,
                    sticky="nsew",
                )

                ybar.grid(
                    row=0,
                    column=1,
                    sticky="ns",
                )

                xbar.grid(
                    row=1,
                    column=0,
                    sticky="ew",
                )

                grid_holder.rowconfigure(0, weight=1)
                grid_holder.columnconfigure(0, weight=1)

                for values in rows:
                    tree.insert(
                        "",
                        "end",
                        values=tuple(
                            str(value)
                            if value is not None
                            else "NULL"
                            for value in values
                        ),
                    )

                status.configure(
                    text=(
                        f"Showing {len(rows)} row(s) "
                        "| Maximum 200 | Read-only"
                    )
                )

            except Exception as exc:
                status.configure(
                    text=f"Could not read table: {exc}"
                )

        def load_tables(_event=None):

            clear_grid()
            table_box.set("")
            table_box["values"] = ()

            try:
                record = selected_record()

                tables = self.sqlite_service.list_tables(
                    Path(record["source_path"])
                )

                table_box["values"] = tables

                if tables:
                    table_box.current(0)
                    draw_rows()
                else:
                    status.configure(
                        text="No tables found."
                    )

            except Exception as exc:
                status.configure(
                    text=f"Database error: {exc}"
                )

        pending = queue.Queue()
        busy = False

        def inspect(title, action, operation, requires_table=False):
            nonlocal busy
            if busy:
                return
            try:
                record = selected_record()
                path = Path(record["source_path"])
                case_dir = context.case_directory()
                case = context.get_case()
                examiner = case["examiner"]
                details = {"evidence_id": record["evidence_id"]}
                args = (path,)
                if requires_table:
                    table = table_box.get()
                    if not table:
                        raise ValueError("Select a table first.")
                    args = (path, table)
                    details["table"] = table
            except Exception as exc:
                context.notify(title, str(exc))
                return
            busy = True
            status.configure(text=f"{title} in progress...")
            progress.start(12)
            for button in inspection_buttons:
                button.configure(state="disabled")

            def worker():
                try:
                    result = operation(*args)
                    self.audit_service.record_event(case_dir, examiner, action, details)
                    pending.put((title, result, None, case_dir))
                except Exception as exc:
                    pending.put((title, None, str(exc), case_dir))

            threading.Thread(target=worker, daemon=True).start()

        def poll():
            nonlocal busy
            try:
                title, result, error, case_dir = pending.get_nowait()
            except queue.Empty:
                pass
            else:
                busy = False
                progress.stop()
                for button in inspection_buttons:
                    button.configure(state="normal")
                if context.case_directory() == case_dir:
                    if error is not None:
                        status.configure(text=f"{title} failed")
                        context.notify(title, error)
                    else:
                        show_result(title, result)
                        status.configure(text=f"{title} completed | Read-only")
            parent.after(100, poll)

        def header_info():
            inspect("Database Header", "sqlite_header_viewed", self.sqlite_service.get_header)

        def sidecar_info():
            inspect("Sidecar Inventory", "sqlite_sidecars_viewed", self.sqlite_service.get_sidecars)

        def database_info():
            inspect(
                "Database Statistics",
                "sqlite_statistics_viewed",
                self.sqlite_service.get_database_statistics,
            )

        def integrity_check():
            inspect(
                "Database Integrity Check",
                "sqlite_integrity_checked",
                self.sqlite_service.check_integrity,
            )

        def schema_info():
            inspect(
                "Table Schema",
                "sqlite_schema_viewed",
                self.sqlite_service.get_schema,
                requires_table=True,
            )

        def table_info():
            inspect(
                "Table Statistics",
                "sqlite_table_statistics_viewed",
                self.sqlite_service.get_table_statistics,
                requires_table=True,
            )

        def refresh():

            evidence_records.clear()

            evidence_box.set("")
            table_box.set("")

            evidence_box["values"] = ()
            table_box["values"] = ()

            clear_grid()

            case_dir = context.case_directory()

            if not case_dir:
                status.configure(
                    text="Open a case to inspect a database."
                )
                return

            try:
                records = (
                    self.evidence_service.list_evidence(
                        case_dir
                    )
                )

                for record in records:
                    label = (
                        f"{record['file_name']}  |  "
                        f"{record['evidence_id'][:8]}"
                    )

                    evidence_records[label] = record

                evidence_box["values"] = list(
                    evidence_records
                )

                status.configure(
                    text=(
                        f"{len(records)} evidence "
                        "item(s) available"
                    )
                )

            except Exception as exc:
                status.configure(
                    text=f"Evidence loading failed: {exc}"
                )

        evidence_box.bind(
            "<<ComboboxSelected>>",
            load_tables,
        )

        table_box.bind(
            "<<ComboboxSelected>>",
            lambda _event: draw_rows(),
        )

        ttk.Button(
            toolbar,
            text="Load tables",
            command=load_tables,
        ).pack(side="left")

        progress = ttk.Progressbar(tools, mode="indeterminate")
        progress.pack(side="bottom", fill="x", pady=4)
        inspection_buttons = []
        extra_tools = ttk.Frame(parent)
        extra_tools.pack(fill="x", before=status, pady=(0, 6))
        for label, command in [
            ("Refresh", refresh),
            ("Database Info", database_info),
            ("Integrity Check", integrity_check),
            ("Table Schema", schema_info),
            ("Table Statistics", table_info),
            ("Database Header", header_info),
            ("Sidecar Inventory", sidecar_info),
        ]:
            button = ttk.Button(
                extra_tools if label in ("Database Header", "Sidecar Inventory") else tools,
                text=label, command=command,
            )
            button.pack(side="left", padx=(0, 6))
            inspection_buttons.append(button)

        parent.after(100, poll)
        self.refresh = refresh
        refresh()


def create_plugin():
    return SQLiteViewer()
