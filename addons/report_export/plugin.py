"""HTML case report presentation add-on."""

from pathlib import Path
from tkinter import filedialog, ttk

from cybrot.application.services import ReportService


class CaseReport:
    name = "Case Report"
    version = "1.0.0"
    description = "Export an HTML case inventory with evidence hashes and audit history."

    def __init__(self) -> None:
        self.report_service = ReportService()

    def create_page(self, parent: ttk.Frame, context):
        ttk.Label(parent, text="Case report", font=("Segoe UI", 16, "bold")).pack(anchor="w")
        ttk.Label(parent, text="Generate an HTML inventory report with case metadata, evidence references, and recent audit events.",
                  foreground="#64778c", wraplength=900).pack(anchor="w", pady=(4, 14))
        ttk.Label(parent, text="HTML export includes the case inventory, supported parsed records, and audit history.",
                  foreground="#64778c", wraplength=900).pack(anchor="w", pady=(0, 14))
        status = ttk.Label(parent, text="No case open", foreground="#64778c")
        status.pack(anchor="w")

        def export_report():
            case = context.get_case()
            case_dir = context.case_directory()
            if not case or not case_dir:
                context.notify("No case open", "Open or create a case before exporting a report.")
                return
            target = filedialog.asksaveasfilename(
                title="Save case report", parent=parent.winfo_toplevel(),
                initialdir=str(case_dir / "exports"),
                initialfile=f"{case['case_id']}-inventory-report.html",
                defaultextension=".html", filetypes=[("HTML report", "*.html")],
            )
            if not target:
                return
            try:
                result = self.report_service.export_html(case_dir, case, Path(target))
            except Exception as exc:
                status.configure(text="Report export failed")
                context.notify("Report export failed", str(exc))
                return
            context.refresh_case()
            status.configure(text=f"Report saved: {result.output_path}  |  SHA-256: {result.sha256}")

        ttk.Button(parent, text="Export HTML case report", command=export_report).pack(anchor="w", pady=(14, 0))


def create_plugin():
    return CaseReport()

