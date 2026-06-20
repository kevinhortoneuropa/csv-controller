"""
watcher.py — Lightweight watchdog file-system event handler.

CSVWatcher wraps a single-file monitor and fires a callback whenever
that file is modified on disk.  A 500 ms debounce prevents duplicate
events that some editors emit on a single save.
"""

import os
import time

from watchdog.events import FileSystemEventHandler


class CSVWatcher(FileSystemEventHandler):
    """
    Watches one CSV file and calls *callback* when it is modified.

    Parameters
    ----------
    filepath : str
        Absolute or relative path to the CSV file to watch.
    callback : callable
        Zero-argument function called on the watchdog thread whenever
        the file is modified.  Route to the main thread with `after(0, …)`.
    """

    # Minimum seconds between two consecutive event firings (debounce)
    DEBOUNCE_SECS: float = 0.5

    def __init__(self, filepath: str, callback) -> None:
        super().__init__()
        self._path       = os.path.abspath(filepath)
        self._callback   = callback
        self._last_event = 0.0   # timestamp of the last fired event

    # ── watchdog override ─────────────────────────────────────────────────────

    def on_modified(self, event) -> None:
        """Called by watchdog whenever anything in the watched directory changes."""
        # Ignore directory events and events for other files
        if event.is_directory:
            return
        if os.path.abspath(event.src_path) != self._path:
            return

        # Debounce: skip if a callback was already fired very recently
        now = time.time()
        if now - self._last_event < self.DEBOUNCE_SECS:
            return

        self._last_event = now
        self._callback()
