"""
ui/statusbar.py — StatusBarMixin

Builds the thin status bar pinned to the bottom of the window and keeps
its text in sync with the currently loaded CSV file.

Displayed info: filename | row count | column count | last-refreshed time
"""

import os
from datetime import datetime

import customtkinter as ctk
from config import palette


class StatusBarMixin:
    """Mixin that builds and updates the bottom status bar."""

    # ── Builder ───────────────────────────────────────────────────────────────

    def _build_status_bar(self) -> None:
        """Create the status bar frame and its single text label."""
        pal = palette()

        self._status_bar = ctk.CTkFrame(
            self, height=30, corner_radius=0, fg_color=pal["status_bg"]
        )
        self._status_bar.pack(side="bottom", fill="x")
        self._status_bar.pack_propagate(False)

        self._status_label = ctk.CTkLabel(
            self._status_bar,
            text="No file open",
            font=ctk.CTkFont("Segoe UI", 11),
            text_color=pal["sub_text"],
            anchor="w",
        )
        self._status_label.pack(side="left", padx=12)

    # ── Updater ───────────────────────────────────────────────────────────────

    def _update_status(self) -> None:
        """
        Refresh the status bar text with current file stats.
        Called after every load, save, add, or delete operation.
        """
        if not self._filepath or self._df.empty:
            self._status_label.configure(text="No file open")
            return

        fname = os.path.basename(self._filepath)
        rows  = len(self._df)
        cols  = len(self._df.columns)

        # Windows strftime doesn't support %-I (no leading zero), use %#I instead
        ts = datetime.now().strftime("%#I:%M:%S %p")

        self._status_label.configure(
            text=f"📄 {fname}  |  Rows: {rows:,}  |  Columns: {cols}  |  Last refreshed: {ts}"
        )
