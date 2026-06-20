"""
core/csv_handler.py — CSVHandlerMixin

All CSV I/O logic lives here:
  • open_file()  — file picker → load
  • load_csv()   — read from disk into self._df, then render
  • save_csv()   — write self._df back to disk
  • refresh()    — manual reload triggered by toolbar button or banner
  • _reload_with_flash() — silent auto-reload that highlights new rows green

Encoding fallback: tries UTF-8 first; falls back to latin-1 on decode error.
"""

import os
import time
from tkinter import filedialog

import pandas as pd
from config import palette
from watcher import CSVWatcher


class CSVHandlerMixin:
    """Mixin that adds CSV open / load / save / refresh to App."""

    # ── File picker ───────────────────────────────────────────────────────────

    def open_file(self) -> None:
        """Show a native file picker filtered to .csv files and load the result."""
        path = filedialog.askopenfilename(
            title="Open CSV File",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
        )
        if not path:
            return   # user cancelled the dialog

        self._filepath = path
        self.load_csv()
        self._restart_watcher()   # begin watching the new file

    # ── Load ──────────────────────────────────────────────────────────────────

    def load_csv(self, *, preserve_scroll: bool = False) -> None:
        """
        Read the CSV at self._filepath into self._df, then rebuild the table.
        Shows an error dialog on missing file or parse failure.
        """
        if not self._filepath:
            return
        if not os.path.exists(self._filepath):
            self._show_error("File not found",
                             f"'{self._filepath}' could not be found.")
            return

        try:
            self._df = self._read_csv(self._filepath)
        except Exception as exc:
            self._show_error("Could not open file", str(exc))
            return

        if not preserve_scroll:
            self._loaded_rows = 0
        self._new_row_iids.clear()
        self._cancel_edit()

        self.render_table(preserve_scroll=preserve_scroll)
        self._update_status()
        self.title(f"CSV Viewer — {os.path.basename(self._filepath)}")

    # ── Save ──────────────────────────────────────────────────────────────────

    def save_csv(self) -> None:
        """
        Write self._df back to the open file.
        Shows a warning toast if the file is locked by another process.
        """
        if not self._filepath:
            return
        # Our write triggers the file watcher; ignore events until debounce passes.
        self._ignore_disk_events_until = (
            time.time() + CSVWatcher.DEBOUNCE_SECS + 0.5
        )
        try:
            self._df.to_csv(self._filepath, index=False, encoding="utf-8")
        except PermissionError:
            self.show_toast("⚠️  Could not save — file is in use", warning=True)
        except Exception as exc:
            self.show_toast(f"⚠️  Save error: {exc}", warning=True)

    # ── Manual refresh ────────────────────────────────────────────────────────

    def refresh(self) -> None:
        """Dismiss the file-changed banner and reload from disk."""
        self._hide_banner()
        self.load_csv(preserve_scroll=True)
        self.show_toast("✅  File refreshed")

    # ── Auto-refresh (watchdog path) ──────────────────────────────────────────

    def _reload_with_flash(self) -> None:
        """
        Silently reload the CSV and highlight rows that are new since
        the last load by flashing them green for 2 seconds.
        Used only when Auto Refresh is ON.
        """
        old_iids = set(self._tree.get_children())

        try:
            new_df = self._read_csv(self._filepath)
        except Exception as exc:
            self.show_toast(f"⚠️  Reload failed: {exc}", warning=True)
            return

        self._df = new_df
        self._cancel_edit()
        self.render_table(old_iids=old_iids, preserve_scroll=True)
        self._update_status()

    # ── Internal helper ───────────────────────────────────────────────────────

    @staticmethod
    def _read_csv(path: str) -> pd.DataFrame:
        """
        Read *path* as a CSV, returning a DataFrame with all columns as strings.
        Tries UTF-8 first; falls back to latin-1 on decode error.
        """
        try:
            df = pd.read_csv(path, encoding="utf-8",
                             dtype=str, keep_default_na=False)
        except UnicodeDecodeError:
            df = pd.read_csv(path, encoding="latin-1",
                             dtype=str, keep_default_na=False)
        return df.fillna("")
