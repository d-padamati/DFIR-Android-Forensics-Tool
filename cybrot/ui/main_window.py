"""Main Cybrot window. Case handling stays in the core; feature pages are add-ons."""

from __future__ import annotations

import sys
import queue
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

# Ensure project root is available for package imports
PROJECT_ROOT = Path(__file__).resolve().parents[2]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from cybrot.application.services import CaseService, CreateCaseRequest, EvidenceService
from cybrot.plugin_api import PluginContext
from cybrot.plugin_loader import PluginRecord, discover_plugins
from cybrot.settings import load_settings, save_settings


def application_root() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[2]


class CybrotApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Cybrot Android Forensics Tool")
        self.geometry("1180x760")
        self.minsize(920, 600)
        self.configure(bg="#f3f6fa")
        self.case: dict | None = None
        self.case_service = CaseService()
        self.evidence_service = EvidenceService()
        self.settings = load_settings()
        self.plugin_records: list[PluginRecord] = []
        self._style()
        self._build_shell()
        self._load_addons()
        self._refresh_case()

    def _style(self) -> None:
        style = ttk.Style(self)
        try:
            style.theme_use("vista")
        except tk.TclError:
            style.theme_use("clam")
        style.configure("TFrame", background="#f3f6fa")
        style.configure("Card.TFrame", background="#ffffff")
        style.configure("TLabel", background="#f3f6fa", foreground="#233247", font=("Segoe UI", 10))
        style.configure("Card.TLabel", background="#ffffff", foreground="#233247", font=("Segoe UI", 10))
        style.configure("Brand.TLabel", background="#10243a", foreground="#ffffff", font=("Segoe UI", 17, "bold"))
        style.configure("Subtitle.TLabel", background="#10243a", foreground="#bdcddd", font=("Segoe UI", 10))
        style.configure("TButton", font=("Segoe UI", 10), padding=(10, 7))
        style.configure("Accent.TButton", font=("Segoe UI", 10, "bold"), padding=(11, 8))
        style.configure("Treeview", rowheight=27, font=("Segoe UI", 9))
        style.configure("Treeview.Heading", font=("Segoe UI", 9, "bold"))
        style.configure("TNotebook", background="#f3f6fa", borderwidth=0)
        style.configure("TNotebook.Tab", padding=(16, 9), font=("Segoe UI", 10))

    def _build_shell(self) -> None:
        header = tk.Frame(self, bg="#10243a", height=74)
        header.pack(fill="x")
        header.pack_propagate(False)
        ttk.Label(header, text="CYBROT", style="Brand.TLabel").pack(side="left", padx=(22, 9), pady=16)
        ttk.Label(header, text="ANDROID FORENSICS TOOL", style="Subtitle.TLabel").pack(side="left", pady=20)
        self.case_label = ttk.Label(header, text="No case open", style="Subtitle.TLabel")
        self.case_label.pack(side="right", padx=22)

        toolbar = ttk.Frame(self, padding=(18, 12))
        toolbar.pack(fill="x")
        ttk.Button(toolbar, text="New case", style="Accent.TButton", command=self.new_case).pack(side="left")
        ttk.Button(toolbar, text="Open case", command=self.open_case_dialog).pack(side="left", padx=8)
        self.import_button = ttk.Button(toolbar, text="Add evidence files", command=self.add_evidence, state="disabled")
        self.import_button.pack(side="left")
        self.import_folder_button = ttk.Button(toolbar, text="Add evidence folder", command=self.add_evidence_folder, state="disabled")
        self.import_folder_button.pack(side="left", padx=(8, 0))
        ttk.Label(toolbar, text="Case files stay on this computer", foreground="#60758b").pack(side="right")

        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True, padx=18, pady=(0, 18))
        self.overview_page = ttk.Frame(self.notebook, padding=20)
        self.notebook.add(self.overview_page, text="Overview")
        self._build_overview()
        self.addons_page = ttk.Frame(self.notebook, padding=16)
        self.notebook.add(self.addons_page, text="Add-ons")

    def _build_overview(self) -> None:
        ttk.Label(self.overview_page, text="Investigation workspace", font=("Segoe UI", 19, "bold")).pack(anchor="w")
        ttk.Label(self.overview_page, text="Manage case metadata and install optional feature add-ons.",
                  foreground="#64778c").pack(anchor="w", pady=(3, 18))
        card = ttk.LabelFrame(self.overview_page, text="Current case", padding=16)
        card.pack(fill="x", pady=(0, 16))
        self.case_summary = ttk.Label(card, text="No case is open. Create a case to begin.", style="Card.TLabel", justify="left")
        self.case_summary.pack(anchor="w")
        quick = ttk.LabelFrame(self.overview_page, text="Getting started", padding=16)
        quick.pack(fill="x")
        lines = [
            "1. Create a case and choose an empty folder for its case database.",
            "2. Add evidence files. Cybrot records their paths and calculates SHA-256 hashes.",
            "3. Use the Add-ons tab to see installed feature pages and their versions.",
            "4. Keep original evidence at its source path; the current importer does not copy it.",
        ]
        for line in lines:
            ttk.Label(quick, text=line, style="Card.TLabel").pack(anchor="w", pady=3)

    def _load_addons(self) -> None:
        addons_dir = application_root() / "addons"
        disabled = set(self.settings.get("disabled_addons", []))
        self.plugin_records = discover_plugins(addons_dir, disabled)
        for record in self.plugin_records:
            if not record.enabled or not record.instance or record.error:
                continue
            try:
                page = ttk.Frame(self.notebook, padding=14)
                record.instance.create_page(page, self._plugin_context())
                self.notebook.add(page, text=record.name)
            except Exception as exc:
                record.error = f"Could not create add-on page: {exc}"
        self._build_addons_page()

    def _build_addons_page(self) -> None:
        for child in self.addons_page.winfo_children():
            child.destroy()
        ttk.Label(self.addons_page, text="Feature add-ons", font=("Segoe UI", 17, "bold")).pack(anchor="w")
        ttk.Label(self.addons_page,
                  text="Add-ons live in the app's addons folder. Enable or disable them here; restart Cybrot to apply changes.",
                  foreground="#64778c", wraplength=900).pack(anchor="w", pady=(4, 14))
        table = ttk.Treeview(self.addons_page, columns=("version", "state", "description", "status"), show="tree headings", height=12)
        table.heading("#0", text="Add-on")
        for column, title, width in [("version", "Version", 90), ("state", "Enabled", 80),
                                     ("description", "Description", 430), ("status", "Status", 260)]:
            table.heading(column, text=title)
            table.column(column, width=width, anchor="w")
        table.pack(fill="both", expand=True)
        for record in self.plugin_records:
            status = record.error or "Ready"
            table.insert("", "end", iid=record.plugin_id, text=record.name,
                         values=(record.version, "Yes" if record.enabled else "No", record.description, status))
        controls = ttk.Frame(self.addons_page)
        controls.pack(fill="x", pady=(12, 0))
        ttk.Button(controls, text="Enable / disable selected", command=lambda: self.toggle_addon(table)).pack(side="left")
        ttk.Label(controls, text="Only install add-ons from sources you trust; add-on code runs with your Windows account permissions.",
                  foreground="#8a5b30", wraplength=620).pack(side="right")
        if not self.plugin_records:
            ttk.Label(self.addons_page, text="No add-ons found. Add a folder containing plugin.json and plugin.py to the addons directory.",
                      foreground="#64778c").pack(anchor="w", pady=12)

    def toggle_addon(self, table: ttk.Treeview) -> None:
        selection = table.selection()
        if not selection:
            messagebox.showinfo("Select an add-on", "Choose an add-on row first.", parent=self)
            return
        plugin_id = selection[0]
        disabled = set(self.settings.get("disabled_addons", []))
        if plugin_id in disabled:
            disabled.remove(plugin_id)
        else:
            disabled.add(plugin_id)
        self.settings["disabled_addons"] = sorted(disabled)
        record = next((item for item in self.plugin_records if item.plugin_id == plugin_id), None)
        if record:
            record.enabled = plugin_id not in disabled
        try:
            save_settings(self.settings)
            messagebox.showinfo("Add-on setting saved", "Restart Cybrot to apply the change.", parent=self)
            self._build_addons_page()
        except OSError as exc:
            messagebox.showerror("Could not save setting", str(exc), parent=self)

    def _plugin_context(self) -> PluginContext:
        return PluginContext(self._get_case, self._notify, self._refresh_case, self._choose_files)

    def _get_case(self) -> dict | None:
        return self.case

    def _notify(self, title: str, message: str) -> None:
        messagebox.showinfo(title, message, parent=self)

    def _choose_files(self) -> tuple[str, ...]:
        return filedialog.askopenfilenames(parent=self, title="Select files")

    def new_case(self) -> None:
        dialog = CaseDialog(self)
        self.wait_window(dialog)
        if not dialog.result:
            return
        try:
            self.case = self.case_service.create_case(dialog.result)
            self._refresh_case()
        except Exception as exc:
            messagebox.showerror("Could not create case", str(exc), parent=self)

    def open_case_dialog(self) -> None:
        folder = filedialog.askdirectory(title="Select a Cybrot case folder", parent=self)
        if not folder:
            return
        try:
            self.case = self.case_service.open_case(Path(folder))
            self._refresh_case()
        except Exception as exc:
            messagebox.showerror("Could not open case", str(exc), parent=self)

    def add_evidence(self) -> None:
        if not self.case:
            return
        paths = self._choose_files()
        if not paths:
            return
        self._start_background("Hashing and cataloging evidence…", lambda: self._import_files(paths), self._import_complete)

    def add_evidence_folder(self) -> None:
        if not self.case:
            return
        folder = filedialog.askdirectory(title="Select an extracted Android evidence folder", parent=self)
        if not folder:
            return
        case_dir = Path(self.case["directory"])
        actor = self.case["examiner"]
        self._start_background(
            "Hashing and cataloging folder contents…",
            lambda: self.evidence_service.import_directory(
                case_dir, Path(folder), actor),
            self._import_complete,
        )

    def _start_background(self, title: str, work, on_complete) -> None:
        dialog = tk.Toplevel(self)
        dialog.title("Cybrot is working")
        dialog.geometry("420x130")
        dialog.resizable(False, False)
        dialog.transient(self)
        dialog.grab_set()
        body = ttk.Frame(dialog, padding=20)
        body.pack(fill="both", expand=True)
        ttk.Label(body, text=title).pack(anchor="w", pady=(0, 12))
        progress = ttk.Progressbar(body, mode="indeterminate", length=370)
        progress.pack(fill="x")
        progress.start(12)
        for button in (self.import_button, self.import_folder_button):
            button.configure(state="disabled")
        result_queue: queue.Queue = queue.Queue()

        def safe_worker():
            try:
                result_queue.put((True, work()))
            except Exception as exc:
                result_queue.put((False, exc))

        threading.Thread(target=safe_worker, daemon=True).start()

        def poll():
            try:
                succeeded, result = result_queue.get_nowait()
            except queue.Empty:
                self.after(100, poll)
                return
            progress.stop()
            dialog.destroy()
            if self.case:
                self.import_button.configure(state="normal")
                self.import_folder_button.configure(state="normal")
            if succeeded:
                on_complete(result)
            else:
                messagebox.showerror("Evidence import failed", str(result), parent=self)

        self.after(100, poll)

    def _import_complete(self, added: list[dict]) -> None:
        failed = sum(item["hash_status"] != "complete" for item in added)
        text = f"Cataloged {len(added)} file(s). Original files were referenced in place."
        if failed:
            text += f"\nHashing failed for {failed} file(s)."
        self._refresh_case()
        messagebox.showinfo("Evidence import complete", text, parent=self)

    def _import_files(self, paths: tuple[str, ...]) -> list[dict]:
        if not self.case:
            raise ValueError("Open a case before importing evidence.")
        return self.evidence_service.import_files(
            Path(self.case["directory"]), [Path(item) for item in paths], self.case["examiner"])

    def _refresh_case(self) -> None:
        if not self.case:
            self.case_label.configure(text="No case open")
            self.import_button.configure(state="disabled")
            self.import_folder_button.configure(state="disabled")
            self.case_summary.configure(text="No case is open. Create a case to begin.")
            return
        evidence_count = len(self.evidence_service.list_evidence(Path(self.case["directory"])))
        self.case_label.configure(text=f"CASE  {self.case['case_id']}")
        self.import_button.configure(state="normal")
        self.import_folder_button.configure(state="normal")
        self.case_summary.configure(text=(
            f"{self.case['name']}\nCase ID: {self.case['case_id']}    Examiner: {self.case['examiner']}\n"
            f"Evidence files: {evidence_count}\nCase folder: {self.case['directory']}\n"
            f"Created: {self.case['created_at']}"
        ))
        for record in self.plugin_records:
            refresh = getattr(record.instance, "refresh", None) if record.instance else None
            if callable(refresh):
                try:
                    refresh()
                except Exception as exc:
                    record.error = f"Refresh failed: {exc}"


class CaseDialog(tk.Toplevel):
    def __init__(self, parent: CybrotApp) -> None:
        super().__init__(parent)
        self.parent = parent
        self.result: CreateCaseRequest | None = None
        self.title("Create a Cybrot case")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        body = ttk.Frame(self, padding=20)
        body.pack(fill="both", expand=True)
        ttk.Label(body, text="New investigation case", font=("Segoe UI", 16, "bold")).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 14))
        self.fields: dict[str, ttk.Entry] = {}
        definitions = [("case_id", "Case ID *"), ("name", "Case name *"),
                       ("examiner", "Examiner *"), ("organization", "Organization"),
                       ("notes", "Notes")]
        for row, (key, label) in enumerate(definitions, 1):
            ttk.Label(body, text=label).grid(row=row, column=0, sticky="w", padx=(0, 14), pady=5)
            entry = ttk.Entry(body, width=48)
            entry.grid(row=row, column=1, sticky="ew", pady=5)
            self.fields[key] = entry
        self.folder_var = tk.StringVar()
        ttk.Label(body, text="Case folder *").grid(row=6, column=0, sticky="w", padx=(0, 14), pady=5)
        folder_row = ttk.Frame(body)
        folder_row.grid(row=6, column=1, sticky="ew")
        ttk.Entry(folder_row, textvariable=self.folder_var, width=37).pack(side="left", fill="x", expand=True)
        ttk.Button(folder_row, text="Browse…", command=self._browse).pack(side="left", padx=(6, 0))
        buttons = ttk.Frame(body)
        buttons.grid(row=7, column=0, columnspan=2, sticky="e", pady=(18, 0))
        ttk.Button(buttons, text="Cancel", command=self.destroy).pack(side="left", padx=6)
        ttk.Button(buttons, text="Create case", style="Accent.TButton", command=self._submit).pack(side="left")
        body.columnconfigure(1, weight=1)
        self.fields["case_id"].focus_set()
        self.bind("<Return>", lambda _event: self._submit())

    def _browse(self) -> None:
        folder = filedialog.askdirectory(title="Choose an empty case folder", parent=self, mustexist=False)
        if folder:
            self.folder_var.set(folder)

    def _submit(self) -> None:
        values = {key: entry.get().strip() for key, entry in self.fields.items()}
        folder = self.folder_var.get().strip()
        for required in ("case_id", "name", "examiner"):
            if not values[required]:
                messagebox.showerror("Required field", f"{required.replace('_', ' ').title()} is required.", parent=self)
                return
        if not folder:
            messagebox.showerror("Choose a folder", "Select a folder for this case.", parent=self)
            return
        self.result = CreateCaseRequest(
            case_dir=Path(folder), case_id=values["case_id"], name=values["name"],
            examiner=values["examiner"], organization=values["organization"], notes=values["notes"],
        )
        self.destroy()

