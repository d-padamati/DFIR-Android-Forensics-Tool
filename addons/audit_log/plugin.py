"""Built-in audit history add-on."""

from tkinter import ttk

from cybrot.application.services import AuditService


class AuditLog:
    name = "Audit Log"
    version = "1.0.0"
    description = "Browse case events and recorded processing actions."

    def __init__(self) -> None:
        self.audit_service = AuditService()

    def create_page(self, parent: ttk.Frame, context):
        header = ttk.Frame(parent)
        header.pack(fill="x", pady=(0, 12))
        ttk.Label(header, text="Case audit log", font=("Segoe UI", 16, "bold")).pack(side="left")
        tree = ttk.Treeview(parent, columns=("time", "actor", "action", "details"), show="headings")
        for column, title, width in [("time", "UTC time", 170), ("actor", "Actor", 130),
                                     ("action", "Action", 170), ("details", "Details", 560)]:
            tree.heading(column, text=title)
            tree.column(column, width=width, anchor="w")
        tree.pack(fill="both", expand=True)
        status = ttk.Label(parent, text="No case open", foreground="#64778c")
        status.pack(anchor="w", pady=(8, 0))

        def refresh():
            for row in tree.get_children():
                tree.delete(row)
            case_dir = context.case_directory()
            if not case_dir:
                status.configure(text="Open or create a case to view its audit log.")
                return
            events = self.audit_service.list_events(case_dir, limit=1000)
            for event in events:
                tree.insert("", "end", values=(event["occurred_at"], event["actor"],
                    event["action"], event["details_json"]))
            status.configure(text=f"Showing {len(events)} event(s)")

        ttk.Button(header, text="Refresh", command=refresh).pack(side="right")
        self.refresh = refresh
        refresh()


def create_plugin():
    return AuditLog()

