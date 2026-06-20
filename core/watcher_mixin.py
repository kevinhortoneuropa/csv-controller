"""
core/watcher_mixin.py — WatcherMixin

Manages the watchdog Observer lifecycle and routes file-change events
from the background thread back to the Tk main thread via self.after(0, …).

Flow
----
1. open_file() or _restart_watcher() calls start_watcher(path)
2. watchdog fires CSVWatcher.on_modified() on a background thread
3. on_modified() calls _on_file_changed() (the callback passed to CSVWatcher)
4. _on_file_changed() schedules _handle_file_change() on the main thread
5. _handle_file_change() decides: auto-reload with flash OR show banner
"""

import os
import time

from watchdog.observers import Observer
from watcher import CSVWatcher


class WatcherMixin:
    """Mixin that adds file-watching start/stop/event-routing to App."""

    # ── Public control ────────────────────────────────────────────────────────

    def start_watcher(self, path: str) -> None:
        """
        Start a watchdog Observer that watches the directory containing *path*
        and fires on changes to *path* only.
        Stops any existing observer first.
        """
        self.stop_watcher()

        directory = os.path.dirname(os.path.abspath(path))
        handler   = CSVWatcher(path, self._on_file_changed)

        self._observer = Observer()
        self._observer.schedule(handler, directory, recursive=False)
        self._observer.daemon = True   # exits automatically when the main thread exits
        self._observer.start()

    def stop_watcher(self) -> None:
        """Stop the watchdog Observer and wait for its thread to finish."""
        if self._observer and self._observer.is_alive():
            self._observer.stop()
            self._observer.join(timeout=2)
        self._observer = None

    def _restart_watcher(self) -> None:
        """Convenience: stop + start for the currently open file."""
        if self._filepath:
            self.start_watcher(self._filepath)

    # ── Event routing ─────────────────────────────────────────────────────────

    def _on_file_changed(self) -> None:
        """
        Called by CSVWatcher on the watchdog background thread.
        Marshals the event onto the Tk main thread using after().
        """
        self.after(0, self._handle_file_change)

    def _handle_file_change(self) -> None:
        """
        Runs on the Tk main thread.
        Decides whether to silently reload (Auto Refresh ON)
        or show the banner (Auto Refresh OFF).
        Also handles the edge case where the file was deleted.
        """
        if not self._filepath or not os.path.exists(self._filepath):
            self._show_error(
                "File not found",
                "The open CSV file was deleted or moved.",
            )
            return

        # Ignore changes caused by this app's own save_csv() writes.
        if time.time() < self._ignore_disk_events_until:
            return

        if self._auto_refresh:
            self._reload_with_flash()   # defined in CSVHandlerMixin
        else:
            self._show_banner()         # defined in BannerMixin
