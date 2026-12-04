"""Main Cybrot window. Case handling stays in the core; feature pages are add-ons."""

from __future__ import annotations

import math
import sys
import queue
import threading
import time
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
        self.configure(bg="#050505")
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
        self.colors = {
            "bg": "#050505", "panel": "#101010", "panel2": "#181818",
            "border": "#292929", "text": "#f2f2f2", "muted": "#929292",
            "accent": "#39ff14", "accent_hover": "#26d60a",
            "success": "#39ff14", "warning": "#fbbf24", "danger": "#f87171",
        }
        self.configure(bg=self.colors["bg"])
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        c = self.colors
        
        # Force explicit thin borders on the treeview area
        style.layout("Treeview", [
            ('Treeview.treearea', {'sticky': 'nswe', 'border': '1'})
        ])

        style.configure("TFrame", background=c["bg"])
        style.configure("Panel.TFrame", background=c["panel"])
        style.configure("TLabel", background=c["bg"], foreground=c["text"], font=("Segoe UI", 10))
        style.configure("Panel.TLabel", background=c["panel"], foreground=c["text"], font=("Segoe UI", 10))
        style.configure("Muted.TLabel", background=c["bg"], foreground=c["muted"], font=("Segoe UI", 9))
        style.configure("Brand.TLabel", background=c["bg"], foreground="#ffffff", font=("Segoe UI", 23, "bold"))
        style.configure("Subtitle.TLabel", background=c["bg"], foreground=c["muted"], font=("Segoe UI", 9))
        
        style.configure("Accent.TButton", font=("Segoe UI", 10, "bold"), padding=(12, 8),
                        background=c["accent"], foreground="#050505", borderwidth=1, bordercolor=c["border"])
        style.map("Accent.TButton", background=[("active", c["accent_hover"]), ("disabled", c["panel2"])])
        
        style.configure("TButton", font=("Segoe UI", 10), padding=(10, 7),
                        background=c["panel2"], foreground=c["text"], borderwidth=1, bordercolor=c["border"], relief="solid")
        style.map("TButton", background=[("active", c["border"]), ("disabled", c["panel"])],
                  foreground=[("disabled", c["muted"])])
        
        # Thin, defined border for tables
        style.configure("Treeview", background=c["panel"], foreground=c["text"],
                        fieldbackground=c["panel"], rowheight=30, font=("Segoe UI", 9), 
                        borderwidth=1, bordercolor=c["border"], relief="solid")
        style.configure("Treeview.Heading", background=c["panel2"], foreground=c["text"],
                        font=("Segoe UI", 9, "bold"), borderwidth=1, bordercolor=c["border"], relief="solid")
        style.map("Treeview", background=[("selected", "#263326")], foreground=[("selected", "#ffffff")])
        
        style.configure("TLabelframe", background=c["panel"], foreground=c["text"], bordercolor=c["border"], borderwidth=1)
        style.configure("TLabelframe.Label", background=c["panel"], foreground=c["text"],
                        font=("Segoe UI", 10, "bold"))
        
        style.configure("TEntry", fieldbackground=c["panel2"], foreground=c["text"], insertcolor=c["text"], 
                        borderwidth=1, bordercolor=c["border"], relief="solid")
        style.configure("TCombobox", fieldbackground=c["panel2"], background=c["panel2"], foreground=c["text"], 
                        borderwidth=1, bordercolor=c["border"], arrowcolor=c["muted"], relief="solid")
        style.map("TCombobox",
                  fieldbackground=[("readonly", c["panel2"]), ("disabled", c["panel"])],
                  foreground=[("readonly", c["text"]), ("disabled", c["muted"])],
                  selectbackground=[("readonly", c["panel2"])],
                  selectforeground=[("readonly", c["text"])])
        for option, color in (("background", c["panel2"]), ("foreground", c["text"]),
                              ("selectBackground", "#263326"), ("selectForeground", "#ffffff")):
            self.option_add("*TCombobox*Listbox." + option, color)
        style.configure("TProgressbar", troughcolor=c["panel2"], background=c["accent"], borderwidth=0)

    def _build_shell(self) -> None:
        c = self.colors
        header = tk.Frame(self, bg=c["bg"], height=90)
        header.pack(fill="x")
        header.pack_propagate(False)
        logo_path = application_root() / "assets" / "cybrot_logo.png"
        self.logo_image = None
        if logo_path.exists():
            try:
                from PIL import Image, ImageTk
                logo = Image.open(logo_path).convert("RGBA")
                logo.thumbnail((58, 58), Image.Resampling.LANCZOS)
                self.logo_image = ImageTk.PhotoImage(logo)
            except Exception:
                try:
                    self.logo_image = tk.PhotoImage(file=str(logo_path))
                except tk.TclError:
                    self.logo_image = None
        brand = tk.Frame(header, bg=c["bg"])
        brand.pack(side="left", padx=(20, 12), pady=10)
        if self.logo_image:
            tk.Label(brand, image=self.logo_image, bg=c["bg"]).pack(side="left", padx=(0, 12))
        brand_text = tk.Frame(brand, bg=c["bg"])
        brand_text.pack(side="left", anchor="center")
        wordmark = tk.Frame(brand_text, bg=c["bg"])
        wordmark.pack(anchor="w")
        tk.Label(wordmark, text="CYBR", bg=c["bg"], fg="#ffffff",
                 font=("Segoe UI", 23, "bold")).pack(side="left")
        self.rotating_o = RotatingO(wordmark, bg=c["bg"], fg=c["accent"], size=32)
        self.rotating_o.pack(side="left", padx=(1, 0), pady=(3, 0))
        tk.Label(wordmark, text="T", bg=c["bg"], fg="#ffffff",
                 font=("Segoe UI", 23, "bold")).pack(side="left")
        ttk.Label(brand_text, text="ANDROID FORENSICS", style="Subtitle.TLabel").pack(anchor="w")
        self.case_label = ttk.Label(header, text="NO CASE OPEN", style="Subtitle.TLabel")
        self.case_label.pack(side="right", padx=22)

        toolbar = tk.Frame(self, bg=c["panel"], padx=18, pady=12)
        toolbar.pack(fill="x")

        ttk.Label(toolbar, text="Evidence is referenced in place • SHA-256 integrity",
                  style="Muted.TLabel").pack(side="bottom", anchor="e")

        self.new_case_btn = RoundedButton(
            toolbar, text="+  New case", command=self.new_case,
            bg=c["accent"], fg="#050505", hover_bg=c["accent_hover"],
            border="#0a2a0a", radius=8, bold=True,
        )
        self.new_case_btn.pack(side="left")

        self.open_case_btn = RoundedButton(
            toolbar, text="Open case", command=self.open_case_dialog,
            bg=c["panel2"], fg=c["text"], hover_bg=c["border"],
            border=c["border"], radius=8,
        )
        self.open_case_btn.pack(side="left", padx=8)

        self.import_button = RoundedButton(
            toolbar, text="Add evidence files", command=self.add_evidence,
            bg=c["panel2"], fg=c["text"], hover_bg=c["border"],
            border=c["border"], radius=8,
        )
        self.import_button.pack(side="left")
        self.import_button.set_enabled(False)

        self.import_folder_button = RoundedButton(
            toolbar, text="Add evidence folder", command=self.add_evidence_folder,
            bg=c["panel2"], fg=c["text"], hover_bg=c["border"],
            border=c["border"], radius=8,
        )
        self.import_folder_button.pack(side="left", padx=(8, 0))
        self.import_folder_button.set_enabled(False)



        self.notebook = RoundedNotebook(self)
        self.notebook.pack(fill="both", expand=True, padx=16, pady=(16, 16))
        
        self.overview_page = tk.Frame(self.notebook.container, bg=c["panel"], padx=20, pady=20)
        self.notebook.add(self.overview_page, text="Overview")
        self._build_overview()
        
        self.addons_page = tk.Frame(self.notebook.container, bg=c["panel"], padx=16, pady=16)
        self.notebook.add(self.addons_page, text="Add-ons")

    def _build_overview(self) -> None:
        c = self.colors
        tk.Label(self.overview_page, text="Investigation workspace", bg=c["panel"], fg=c["text"],
                 font=("Segoe UI", 20, "bold")).pack(anchor="w")
        tk.Label(self.overview_page, text="Manage your case, evidence and forensic feature modules.",
                 bg=c["panel"], fg=c["muted"], font=("Segoe UI", 10)).pack(anchor="w", pady=(4, 18))
        
        current = RoundedPanel(self.overview_page, bg=c["panel2"], border=c["border"], radius=16)
        current.pack(fill="x", pady=(0, 16))
        tk.Label(current.content, text="CURRENT CASE", bg=c["panel2"], fg=c["text"],
                 font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(0, 8))
        self.case_summary = tk.Label(current.content, text="No case is open. Create a case to begin.",
                                     bg=c["panel2"], fg=c["text"], justify="left")
        self.case_summary.pack(anchor="w")
        
        quick = RoundedPanel(self.overview_page, bg=c["panel2"], border=c["border"], radius=16)
        quick.pack(fill="x")
        tk.Label(quick.content, text="GETTING STARTED", bg=c["panel2"], fg=c["text"],
                 font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(0, 8))
        lines = [
            "01   Create a case and choose a folder for its case database.",
            "02   Add evidence files. Cybrot records their paths and calculates SHA-256 hashes.",
            "03   Use the feature tabs to examine evidence with installed add-ons.",
            "04   Preserve originals; the current importer references source files in place.",
        ]
        for line in lines:
            tk.Label(quick.content, text=line, bg=c["panel2"], fg=c["text"],
                     font=("Segoe UI", 10)).pack(anchor="w", pady=5)

    def _load_addons(self) -> None:
        addons_dir = application_root() / "addons"
        disabled = set(self.settings.get("disabled_addons", []))
        self.plugin_records = discover_plugins(addons_dir, disabled)
        for record in self.plugin_records:
            if not record.enabled or not record.instance or record.error:
                continue
            try:
                page = tk.Frame(self.notebook.container, bg=self.colors["panel"], padx=14, pady=14)
                record.instance.create_page(page, self._plugin_context())
                self.notebook.add(page, text=record.name)
            except Exception as exc:
                record.error = f"Could not create add-on page: {exc}"
        self._build_addons_page()

    def _build_addons_page(self) -> None:
        for child in self.addons_page.winfo_children():
            child.destroy()
        tk.Label(self.addons_page, text="Feature add-ons", bg=self.colors["panel"], fg=self.colors["text"],
                 font=("Segoe UI", 17, "bold")).pack(anchor="w")
        tk.Label(self.addons_page, text="Add-ons live in the app's addons folder. Enable or disable them here; "
                                        "restart Cybrot to apply changes.",
                 bg=self.colors["panel"], fg="#64778c", font=("Segoe UI", 10), wraplength=900).pack(anchor="w", pady=(4, 14))
        
        table = ttk.Treeview(self.addons_page, columns=("version", "state", "description", "status"),
                             show="tree headings", height=12)
        table.heading("#0", text="Add-on")
        for column, title, width in [("version", "Version", 90), ("state", "Enabled", 80),
                                     ("description", "Description", 430), ("status", "Status", 260)]:
            table.heading(column, text=title)
            table.column(column, width=width, anchor="w")
        table.pack(fill="both", expand=True)
        for record in self.plugin_records:
            status = record.error or "Ready"
            table.insert("", "end", iid=record.plugin_id, text=record.name,
                         values=(record.version, "Yes" if record.enabled else "No",
                                 record.description, status))
        controls = tk.Frame(self.addons_page, bg=self.colors["panel"])
        controls.pack(fill="x", pady=(12, 0))
        ttk.Button(controls, text="Enable / disable selected",
                   command=lambda: self.toggle_addon(table)).pack(side="left")
        tk.Label(controls, text="Only install add-ons from sources you trust; add-on code runs with "
                                "your Windows account permissions.",
                 bg=self.colors["panel"], fg="#8a5b30", font=("Segoe UI", 10), wraplength=620).pack(side="right")
        if not self.plugin_records:
            tk.Label(self.addons_page, text="No add-ons found. Add a folder containing plugin.json and "
                                            "plugin.py to the addons directory.",
                     bg=self.colors["panel"], fg="#64778c", font=("Segoe UI", 10)).pack(anchor="w", pady=12)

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
            messagebox.showinfo("Add-on setting saved", "Restart Cybrot to apply the change.",
                                parent=self)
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
        self._start_background("Hashing and cataloging evidence…",
                               lambda: self._import_files(paths), self._import_complete)

    def add_evidence_folder(self) -> None:
        if not self.case:
            return
        folder = filedialog.askdirectory(title="Select an extracted Android evidence folder",
                                         parent=self)
        if not folder:
            return
        case_dir = Path(self.case["directory"])
        actor = self.case["examiner"]
        self._start_background(
            "Hashing and cataloging folder contents…",
            lambda: self.evidence_service.import_directory(case_dir, Path(folder), actor),
            self._import_complete,
        )

    def _start_background(self, title: str, work, on_complete) -> None:
        dialog = tk.Toplevel(self)
        dialog.title("Cybrot is working")
        dialog.geometry("420x130")
        dialog.resizable(False, False)
        dialog.transient(self)
        dialog.grab_set()
        dialog.protocol("WM_DELETE_WINDOW", lambda: None)
        body = ttk.Frame(dialog, padding=20)
        body.pack(fill="both", expand=True)
        ttk.Label(body, text=title).pack(anchor="w", pady=(0, 12))
        progress = ttk.Progressbar(body, mode="indeterminate", length=370)
        progress.pack(fill="x")
        progress.start(12)
        self.import_button.set_enabled(False)
        self.import_folder_button.set_enabled(False)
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
                self.import_button.set_enabled(True)
                self.import_folder_button.set_enabled(True)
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
            self.import_button.set_enabled(False)
            self.import_folder_button.set_enabled(False)
            self.case_summary.configure(text="No case is open. Create a case to begin.")
            return
        evidence_count = len(self.evidence_service.list_evidence(Path(self.case["directory"])))
        self.case_label.configure(text=f"CASE  {self.case['case_id']}")
        self.import_button.set_enabled(True)
        self.import_folder_button.set_enabled(True)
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


class RoundedNotebook(tk.Frame):
    """A custom Notebook that draws true rounded tabs and a massive rounded container."""
    def __init__(self, parent, **kwargs):
        super().__init__(parent, bg="#050505", bd=0, highlightthickness=0, **kwargs)
        self.colors = parent.colors
        self.border_radius = 16
        
        self.tab_strip = tk.Frame(self, bg="#050505")
        self.tab_strip.pack(fill="x", side="top")
        self.tab_canvas = tk.Canvas(self.tab_strip, bg="#050505", height=34,
                                    highlightthickness=0, bd=0)
        self.tab_scroll = ttk.Scrollbar(self.tab_strip, orient="horizontal",
                                        command=self.tab_canvas.xview)
        self.tab_scroll.pack(side="bottom", fill="x")
        self.tab_canvas.pack(fill="x")
        self.tab_canvas.configure(xscrollcommand=self.tab_scroll.set)
        self.tabs_frame = tk.Frame(self.tab_canvas, bg="#050505")
        self.tab_canvas.create_window(0, 0, anchor="nw", window=self.tabs_frame)
        self.tabs_frame.bind("<Configure>", lambda e: self.tab_canvas.configure(
            scrollregion=self.tab_canvas.bbox("all")))
        
        self.content_bg = tk.Frame(self, bg=self.colors["bg"])
        self.content_bg.pack(fill="both", expand=True)
        
        self.container_canvas = tk.Canvas(self.content_bg, bg="#050505", highlightthickness=0, bd=0)
        self.container_canvas.pack(fill="both", expand=True)
        
        self.container = tk.Frame(self.container_canvas, bg=self.colors["panel"])
        self.window_id = self.container_canvas.create_window(
            0, 0, anchor="nw", window=self.container
        )
        
        self.container_canvas.bind("<Configure>", self._draw_container_bg)
        
        self.tabs = []
        self.active_index = -1
        
    def add(self, child, text=""):
        self.tabs.append({"text": text, "frame": child, "btn": None})
        self._render_tabs()
        if self.active_index == -1:
            self.select(0)
            
    def select(self, index):
        self.active_index = index
        for i, tab in enumerate(self.tabs):
            if i == index:
                tab["frame"].pack(fill="both", expand=True, padx=0, pady=0)
            else:
                tab["frame"].pack_forget()
        self._render_tabs()

    def _draw_container_bg(self, event):
        self.container_canvas.delete("bg_shape")
        w, h = event.width, event.height
        r = self.border_radius
        
        points = [
            r, 0, w - r, 0, w, 0, w, r, w, h - r,
            w, h, w - r, h, r, h, 0, h, 0, h - r,
            0, r, 0, 0, r, 0
        ]
        
        self.container_canvas.create_polygon(
            points, smooth=True, splinesteps=32,
            fill=self.colors["panel"], outline=self.colors["border"], width=1, tags="bg_shape"
        )
        self.container_canvas.tag_lower("bg_shape")
        self.container_canvas.coords(self.window_id, 1, 1)
        self.container_canvas.itemconfigure(
            self.window_id, width=max(1, w - 2), height=max(1, h - 2)
        )

    def _render_tabs(self):
        for child in self.tabs_frame.winfo_children():
            child.destroy()
            
        import tkinter.font as tkfont
        font = tkfont.Font(family="Segoe UI", size=10)
        
        for i, tab in enumerate(self.tabs):
            is_active = (i == self.active_index)
            w = font.measure(tab["text"]) + 32
            h = 34
            
            bg = self.colors["panel"] if is_active else self.colors["panel2"]
            fg = self.colors["accent"] if is_active else self.colors["muted"]
            border = self.colors["border"]
            
            cv = tk.Canvas(self.tabs_frame, width=w, height=h, bg="#050505", highlightthickness=0, bd=0, cursor="hand2")
            cv.pack(side="left", padx=(0, 4))
            
            r = 8
            bottom_y = h + 5 if is_active else h - 1
            
            points = [
                r, 0, w-r, 0, w, 0, w, r, w, bottom_y-r, 
                w, bottom_y, w-r, bottom_y, r, bottom_y, 
                0, bottom_y, 0, bottom_y-r, 0, r, 0, 0, r, 0
            ]
            
            cv.create_polygon(points, smooth=True, splinesteps=32, fill=bg, outline=border, width=1)
            cv.create_text(w/2, h/2, text=tab["text"], fill=fg, font=font)
            
            cv.bind("<Button-1>", lambda e, idx=i: self.select(idx))
            tab["btn"] = cv


class RoundedButton(tk.Frame):
    """Rounded button with hover and disabled states."""
    def __init__(
        self, parent, text, command,
        bg="#181818", fg="#f2f2f2",
        hover_bg=None, border="#292929",
        radius=10, bold=False,
        font_family="Segoe UI", font_size=10,
        padx=14, pady=8
    ):
        import tkinter.font as tkfont
        try:
            parent_bg = str(parent.cget("bg"))
        except Exception:
            parent_bg = "#101010"
        super().__init__(parent, bg=parent_bg, bd=0, highlightthickness=0)
        
        self._font = tkfont.Font(family=font_family, size=font_size, weight="bold" if bold else "normal")
        text_width = self._font.measure(text)
        text_height = self._font.metrics("linespace")
        
        self._button_width = text_width + padx * 2
        self._button_height = text_height + pady * 2
        self._text = text
        self._command = command
        self._bg = bg
        self._fg = fg
        self._hover_bg = hover_bg or bg
        self._border = border
        self._radius = radius
        self._enabled = True
        self._hover = False
        
        self._canvas = tk.Canvas(self, width=self._button_width, height=self._button_height,
                                 bg=parent_bg, highlightthickness=0, bd=0, cursor="hand2")
        self._canvas.pack(fill="both", expand=True)
        
        self._canvas.bind("<Enter>", self._on_enter)
        self._canvas.bind("<Leave>", self._on_leave)
        self._canvas.bind("<Button-1>", self._on_press)
        self._canvas.bind("<ButtonRelease-1>", self._on_release)
        self.after_idle(self._draw)

    def _rounded_rect(self, x1, y1, x2, y2, r, **kwargs):
        points = [
            x1+r, y1, x2-r, y1, x2, y1, x2, y1+r, x2, y2-r,
            x2, y2, x2-r, y2, x1+r, y2, x1, y2, x1, y2-r,
            x1, y1+r, x1, y1, x1+r, y1
        ]
        return self._canvas.create_polygon(points, smooth=True, splinesteps=32, **kwargs)

    def _draw(self):
        if not self.winfo_exists():
            return
        self._canvas.delete("all")
        if not self._enabled:
            fill, fg, border, cursor = "#101010", "#5a5a5a", "#1e1e1e", "arrow"
        else:
            fill = self._hover_bg if self._hover else self._bg
            fg, border, cursor = self._fg, self._border, "hand2"
            
        self._canvas.configure(cursor=cursor)
        self._rounded_rect(1, 1, self._button_width - 1, self._button_height - 1,
                           self._radius, fill=fill, outline=border, width=1)
        self._canvas.create_text(self._button_width / 2, self._button_height / 2,
                                 text=self._text, fill=fg, font=self._font)

    def set_enabled(self, enabled: bool):
        self._enabled = enabled
        self._draw()

    def _on_enter(self, _event):
        if self._enabled:
            self._hover = True
            self._draw()

    def _on_leave(self, _event):
        self._hover = False
        self._draw()

    def _on_press(self, _event):
        if self._enabled:
            self._hover = False
            self._draw()

    def _on_release(self, _event):
        if not self._enabled:
            return
        x, y = self.winfo_pointerxy()
        wx, wy = self.winfo_rootx(), self.winfo_rooty()
        inside = (wx <= x <= wx + self._button_width and wy <= y <= wy + self._button_height)
        self._hover = inside
        self._draw()
        if inside and self._command:
            self._command()


class RotatingO(tk.Label):
    """Smooth rotating green orbit with an anti-aliased fading trail."""
    def __init__(self, parent, bg="#050505", fg="#39ff14", size=36):
        super().__init__(parent, bg=bg, bd=0, highlightthickness=0)
        from PIL import Image, ImageDraw, ImageTk
        self.Image = Image
        self.ImageDraw = ImageDraw
        self.ImageTk = ImageTk
        self.size = size
        self.scale = 4
        self.bg = bg
        self.fg = fg
        self.angle = 0.0
        self.speed = 2.4
        self.delay = 16
        self.photo = None
        self.running = True
        self._last_tick = time.perf_counter()
        S = self.size * self.scale
        self._S = S
        self._cx = self._cy = S / 2
        self._radius = S / 2 - 5 * self.scale
        self._track_color = "#1e2a1e"
        self._track_width = max(1, 1 * self.scale)
        self._trail_len = 110
        self._trail = []
        for i in range(self._trail_len):
            progress = 1 - (i / self._trail_len)
            alpha = int(255 * (progress ** 1.6))
            dot_r = self.scale * (0.45 + progress * 1.3)
            green = int(40 + 215 * progress)
            color = (20, green, 10, alpha)
            self._trail.append((i * 1.35, dot_r, color))
        self._base = Image.new("RGBA", (S, S), self.bg)
        base_draw = ImageDraw.Draw(self._base)
        r = self._radius
        base_draw.ellipse((self._cx - r, self._cy - r, self._cx + r, self._cy + r),
                          outline=self._track_color, width=self._track_width)
        self._sin = {}
        self._cos = {}
        self._animate()

    def _cos_sin(self, deg):
        d = deg % 360
        key = int(d * 2)
        if key not in self._sin:
            rad = math.radians(key / 2)
            self._sin[key] = math.sin(rad)
            self._cos[key] = math.cos(rad)
        return self._cos[key], self._sin[key]

    def _render(self):
        Image = self.Image
        ImageDraw = self.ImageDraw
        S = self._S
        cx, cy, radius = self._cx, self._cy, self._radius
        image = self._base.copy()
        draw = ImageDraw.Draw(image)
        a = self.angle
        for offset_deg, dot_r, color in self._trail:
            ca, sa = self._cos_sin(a - offset_deg)
            x = cx + radius * ca
            y = cy - radius * sa
            draw.ellipse((x - dot_r, y - dot_r, x + dot_r, y + dot_r), fill=color)
        ca, sa = self._cos_sin(a)
        x = cx + radius * ca
        y = cy - radius * sa
        glow = 5 * self.scale
        dot = 2.4 * self.scale
        draw.ellipse((x - glow, y - glow, x + glow, y + glow), fill=(30, 255, 20, 45))
        draw.ellipse((x - dot, y - dot, x + dot, y + dot), fill=self.fg)
        image = image.resize((self.size, self.size), Image.Resampling.LANCZOS)
        return self.ImageTk.PhotoImage(image)

    def _animate(self):
        if not self.running or not self.winfo_exists():
            return
        now = time.perf_counter()
        dt = now - self._last_tick
        self._last_tick = now
        self.angle = (self.angle + self.speed * (dt / 0.016)) % 360
        self.photo = self._render()
        self.configure(image=self.photo)
        self.after(self.delay, self._animate)

    def destroy(self):
        self.running = False
        super().destroy()


class RoundedPanel(tk.Frame):
    """True rounded dashboard panel with no rectangular backing."""
    def __init__(self, parent, bg="#101010", border="#292929", radius=22, padding=20):
        parent_bg = str(parent.cget("bg"))
        super().__init__(parent, bg=parent_bg, bd=0, highlightthickness=0)
        self.bg = bg
        self.border = border
        self.radius = radius
        self.padding = padding
        self.canvas = tk.Canvas(self, bg=parent_bg, highlightthickness=0, bd=0)
        self.canvas.pack(fill="both", expand=True)
        self.content = tk.Frame(self.canvas, bg=bg, bd=0, highlightthickness=0,
                                padx=padding, pady=padding)
        self.window_id = self.canvas.create_window(radius, radius, anchor="nw", window=self.content)
        self.canvas.bind("<Configure>", self._resize)
        self.content.bind("<Configure>", self._fit_content)
        self.after_idle(self._fit_content)

    def _fit_content(self, _event=None):
        if not self.winfo_exists():
            return
        height = self.content.winfo_reqheight() + self.radius * 2
        if self.canvas.winfo_pixels(self.canvas.cget("height")) != height:
            self.canvas.configure(height=height)

    def _resize(self, event):
        self.canvas.delete("panel")
        w, h = event.width, event.height
        r = min(self.radius, w / 3, h / 3)
        points = [
            r, 0, w - r, 0, w, r, w, h - r,
            w - r, h, r, h, 0, h - r, 0, r,
        ]
        self.canvas.create_polygon(points, smooth=True, splinesteps=32,
                                   fill=self.bg, outline=self.border, width=1, tags="panel")
        self.canvas.tag_lower("panel")
        self.canvas.coords(self.window_id, r, r)
        self.canvas.itemconfigure(self.window_id, width=max(1, w - 2 * r))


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
        ttk.Label(body, text="New investigation case",
                  font=("Segoe UI", 16, "bold")).grid(row=0, column=0, columnspan=2,
                                                      sticky="w", pady=(0, 14))
        self.fields: dict[str, ttk.Entry] = {}
        definitions = [("case_id", "Case ID *"), ("name", "Case name *"),
                       ("examiner", "Examiner *"), ("organization", "Organization"),
                       ("notes", "Notes")]
        for row, (key, label) in enumerate(definitions, 1):
            ttk.Label(body, text=label).grid(row=row, column=0, sticky="w",
                                             padx=(0, 14), pady=5)
            entry = ttk.Entry(body, width=48)
            entry.grid(row=row, column=1, sticky="ew", pady=5)
            self.fields[key] = entry
        self.folder_var = tk.StringVar()
        ttk.Label(body, text="Case folder *").grid(row=6, column=0, sticky="w",
                                                   padx=(0, 14), pady=5)
        folder_row = ttk.Frame(body)
        folder_row.grid(row=6, column=1, sticky="ew")
        ttk.Entry(folder_row, textvariable=self.folder_var, width=37).pack(
            side="left", fill="x", expand=True)
        ttk.Button(folder_row, text="Browse…", command=self._browse).pack(
            side="left", padx=(6, 0))
        buttons = ttk.Frame(body)
        buttons.grid(row=7, column=0, columnspan=2, sticky="e", pady=(18, 0))
        ttk.Button(buttons, text="Cancel", command=self.destroy).pack(side="left", padx=6)
        ttk.Button(buttons, text="Create case", style="Accent.TButton",
                   command=self._submit).pack(side="left")
        body.columnconfigure(1, weight=1)
        self.fields["case_id"].focus_set()
        self.bind("<Return>", lambda _event: self._submit())

    def _browse(self) -> None:
        folder = filedialog.askdirectory(title="Choose an empty case folder", parent=self,
                                         mustexist=False)
        if folder:
            self.folder_var.set(folder)

    def _submit(self) -> None:
        values = {key: entry.get().strip() for key, entry in self.fields.items()}
        folder = self.folder_var.get().strip()
        for required in ("case_id", "name", "examiner"):
            if not values[required]:
                messagebox.showerror("Required field",
                                     f"{required.replace('_', ' ').title()} is required.",
                                     parent=self)
                return
        if not folder:
            messagebox.showerror("Choose a folder", "Select a folder for this case.",
                                 parent=self)
            return
        self.result = CreateCaseRequest(
            case_dir=Path(folder), case_id=values["case_id"], name=values["name"],
            examiner=values["examiner"], organization=values["organization"],
            notes=values["notes"],
        )
        self.destroy()