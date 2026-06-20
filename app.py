"""
app.py — App (main application class)

App assembles every mixin into one runnable window.
It owns only the things that belong to no single mixin:
  • Window geometry and centering
  • State variables (all stored on self so mixins can share them)
  • Top-level build order
  • Keyboard shortcut bindings
  • Clean shutdown

Mixin inheritance order (left → right = higher → lower priority):
  CSVHandlerMixin  — open / load / save / refresh
  WatcherMixin     — file-watching start/stop/routing
  ToolbarMixin     — toolbar build, search, theme toggle
  TableMixin       — treeview build, render, lazy-load
  EditorMixin      — inline edit, add/delete row
  BannerMixin      — file-changed banner animation
  ToastMixin       — toast notification animation
  StatusBarMixin   — status bar build & update
"""

import tkinter as tk

import customtkinter as ctk
import pandas as pd
from watchdog.observers import Observer

# ── Business logic mixins ─────────────────────────────────────────────────────
from core.csv_handler   import CSVHandlerMixin
from core.watcher_mixin import WatcherMixin

# ── UI mixins ─────────────────────────────────────────────────────────────────
from ui.toolbar   import ToolbarMixin
from ui.table     import TableMixin
from ui.editor    import EditorMixin
from ui.banner    import BannerMixin
from ui.toast     import ToastMixin
from ui.statusbar import StatusBarMixin

# ── Config (sets ctk defaults at import time) ─────────────────────────────────
from config import WIN_WIDTH, WIN_HEIGHT, WIN_MIN_W, WIN_MIN_H


class App(
    CSVHandlerMixin,
    WatcherMixin,
    ToolbarMixin,
    TableMixin,
    EditorMixin,
    BannerMixin,
    ToastMixin,
    StatusBarMixin,
    ctk.CTk,
):
    """
    CSV Viewer — main window.

    All feature logic lives in the mixin classes above.
    This class is responsible only for initialisation order and global state.
    """

    def __init__(self) -> None:
        super().__init__()

        # ── Shared state (accessed by multiple mixins via self) ────────────────
        self._filepath:     str | None        = None           # currently open CSV path
        self._df:           pd.DataFrame      = pd.DataFrame() # in-memory CSV data
        self._auto_refresh: bool              = False          # watchdog auto-reload flag
        self._observer:     Observer | None   = None           # watchdog observer thread
        self._ignore_disk_events_until: float = 0.0            # skip watcher after self-save

        # Search state
        self._search_term:  str               = ""             # active search query
        self._match_iids:   list[str]         = []             # highlighted row iids
        self._search_pos:   int               = -1             # index into _match_iids

        # Inline editor state
        self._edit_widget:   object | None = None              # tk.Entry overlay
        self._edit_iid:      str | None   = None              # row being edited
        self._edit_col:      int | None   = None              # column index being edited
        self._edit_after_id: str | None   = None              # pending blur-commit timer
        self._delete_popup:  tk.Toplevel | None = None        # row-delete confirm (tk only)

        # Toast state
        self._pending_toasts: int             = 0              # number of visible toasts

        # Banner state
        self._banner_visible: bool            = False          # slide-down banner shown

        # Table / lazy-loading state
        self._col_ids:      list[str]         = []             # ["#", col1, col2, …]
        self._loaded_rows:  int               = 0              # rows currently in treeview
        self._new_row_iids: set[str]          = set()          # rows flashing green

        # ── Window setup ──────────────────────────────────────────────────────
        self.title("CSV Viewer")
        self.minsize(WIN_MIN_W, WIN_MIN_H)
        self.geometry(f"{WIN_WIDTH}x{WIN_HEIGHT}")
        self._center_window(WIN_WIDTH, WIN_HEIGHT)

        # ── Build UI (order matters — status bar must pack before table) ───────
        self._build_toolbar()       # top bar with buttons & search
        self._build_banner()        # collapsible file-changed warning
        self._build_table_area()    # main Treeview grid
        self._build_status_bar()    # bottom info bar

        # ── Global keyboard shortcuts ──────────────────────────────────────────
        self.bind("<Control-f>", lambda _: self._search_entry.focus_set())
        self.bind("<Control-o>", lambda _: self.open_file())
        self.bind("<Escape>",    lambda _: self._cancel_edit())
        self.bind("<F3>",        lambda _: self.goto_search_match(1))
        self.bind("<Shift-F3>",  lambda _: self.goto_search_match(-1))

        # ── Shutdown hook ──────────────────────────────────────────────────────
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _center_window(self, w: int, h: int) -> None:
        """Position the window in the centre of the primary monitor."""
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        self.geometry(f"{w}x{h}+{(sw - w) // 2}+{(sh - h) // 2}")

    def _show_error(self, title: str, message: str) -> None:
        """
        Display a small modal error dialog.
        Defined here (not in a mixin) because it is called by both
        CSVHandlerMixin and WatcherMixin.
        """
        dialog = ctk.CTkToplevel(self)
        dialog.title(title)
        dialog.resizable(False, False)
        dialog.attributes("-topmost", True)
        dialog.geometry("380x160")

        ctk.CTkLabel(
            dialog,
            text=f"⚠️  {title}",
            font=ctk.CTkFont("Segoe UI", 14, "bold"),
        ).pack(pady=(18, 6))

        ctk.CTkLabel(
            dialog,
            text=message,
            font=ctk.CTkFont("Segoe UI", 12),
            wraplength=340,
        ).pack(pady=(0, 14))

        ctk.CTkButton(dialog, text="OK", width=80,
                      command=dialog.destroy).pack()

    def _on_close(self) -> None:
        """Cleanly stop the watchdog observer before destroying the window."""
        if hasattr(self, "_dismiss_delete_popup"):
            self._dismiss_delete_popup()
        self.stop_watcher()
        self.destroy()
