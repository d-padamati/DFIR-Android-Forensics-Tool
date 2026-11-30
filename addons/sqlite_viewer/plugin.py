"""Read-only SQLite evidence browser add-on."""

from pathlib import Path
from tkinter import ttk

from cybrot.application.services import AuditService, EvidenceService, SQLiteViewService


class SQLiteViewer:
    name = "SQLite Viewer"
    version = "1.0.0"
    description = "Inspect tables and rows from SQLite evidence files using read-only connections."

    def __init__(self) -> None:
        self.evidence_service = EvidenceService()
        self.audit_service = AuditService()
        self.sqlite_service = SQLiteViewService()

    def create_page(self, parent: ttk.Frame, context):
        ttk.Label(parent, text="SQLite evidence viewer", font=("Segoe UI", 16, "bold")).pack(anchor="w")
        ttk.Label(parent, text="Open an imported SQLite file using a read-only connection. Each table preview is limited to 200 rows.",
                  foreground="#64778c").pack(anchor="w", pady=(4, 10))
        toolbar = ttk.Frame(parent)
        toolbar.pack(fill="x", pady=(0, 8))
        ttk.Label(toolbar, text="Evidence file:").pack(side="left")
        evidence_box = ttk.Combobox(toolbar, state="readonly", width=46)
        evidence_box.pack(side="left", padx=8)
        ttk.Label(toolbar, text="Table:").pack(side="left")
        table_box = ttk.Combobox(toolbar, state="readonly", width=32)
        table_box.pack(side="left", padx=8)
        status = ttk.Label(parent, text="No case open", foreground="#64778c")
        status.pack(anchor="w", pady=(0, 8))
        grid_holder = ttk.Frame(parent)
        grid_holder.pack(fill="both", expand=True)
        row_tree = None
        evidence_records = {}

        def draw_rows():
            nonlocal row_tree
            case_dir = context.case_directory()
            selected = evidence_box.get()
            record = evidence_records.get(selected)
            table = table_box.get()
            if not case_dir or not record or not table:
                return
            try:
                columns, rows = self.sqlite_service.preview_table(Path(record["source_path"]), table)
                self.audit_service.record_event(case_dir, context.get_case()["examiner"], "raw_database_viewed", {
                    "evidence_id": record["evidence_id"], "table": table, "rows_shown": len(rows),
                })
                if row_tree:
                    row_tree.destroy()
                col_ids = [f"c{index}" for index in range(len(columns))]
                row_tree = ttk.Treeview(grid_holder, columns=col_ids, show="headings")
                for identifier, title in zip(col_ids, columns):
                    row_tree.heading(identifier, text=title)
                    row_tree.column(identifier, width=max(120, min(260, len(title) * 10)), anchor="w")
                ybar = ttk.Scrollbar(grid_holder, orient="vertical", command=row_tree.yview)
                xbar = ttk.Scrollbar(grid_holder, orient="horizontal", command=row_tree.xview)
                row_tree.configure(yscrollcommand=ybar.set, xscrollcommand=xbar.set)
                row_tree.grid(row=0, column=0, sticky="nsew")
                ybar.grid(row=0, column=1, sticky="ns")
                xbar.grid(row=1, column=0, sticky="ew")
                grid_holder.rowconfigure(0, weight=1)
                grid_holder.columnconfigure(0, weight=1)
                for values in rows:
                    row_tree.insert("", "end", values=tuple(str(value) if value is not None else "NULL" for value in values))
                status.configure(text=f"Showing {len(rows)} row(s), at most 200  |  Read-only")
            except Exception as exc:
                status.configure(text=f"Could not read table: {exc}")

        def load_tables(_event=None):
            selected = evidence_records.get(evidence_box.get())
            if not selected:
                return
            try:
                tables = self.sqlite_service.list_tables(Path(selected["source_path"]))
                table_box["values"] = tables
                if tables:
                    table_box.current(0)
                    draw_rows()
                else:
                    status.configure(text="No tables found in this database.")
            except Exception as exc:
                table_box["values"] = ()
                status.configure(text=f"Not a readable SQLite database: {exc}")

        def refresh():
            nonlocal row_tree
            case_dir = context.case_directory()
            evidence_records.clear()
            evidence_box["values"] = ()
            table_box["values"] = ()
            if row_tree:
                row_tree.destroy()
                row_tree = None
            if not case_dir:
                status.configure(text="Open a case to inspect a database.")
                return
            records = self.evidence_service.list_evidence(case_dir)
            for record in records:
                label = f"{record['file_name']}  |  {record['evidence_id'][:8]}"
                evidence_records[label] = record
            labels = list(evidence_records)
            evidence_box["values"] = labels
            status.configure(text=f"{len(records)} evidence item(s) available")

        evidence_box.bind("<<ComboboxSelected>>", load_tables)
        table_box.bind("<<ComboboxSelected>>", lambda _event: draw_rows())
        ttk.Button(toolbar, text="Load tables", command=load_tables).pack(side="left")
        self.refresh = refresh
        refresh()


def create_plugin():
    return SQLiteViewer()

