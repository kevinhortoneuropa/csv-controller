"""
csv_editor.py — Backward-compatibility shim

The application has been refactored into separate modules.
You can still run this file directly; it simply delegates to main.py.

New entry point:  python main.py
Source layout:
    config.py          — colours, palette(), constants
    watcher.py         — CSVWatcher (watchdog handler)
    app.py             — App class (assembles all mixins)
    ui/toolbar.py      — ToolbarMixin
    ui/table.py        — TableMixin
    ui/editor.py       — EditorMixin
    ui/banner.py       — BannerMixin
    ui/toast.py        — ToastMixin
    ui/statusbar.py    — StatusBarMixin
    core/csv_handler.py   — CSVHandlerMixin
    core/watcher_mixin.py — WatcherMixin
"""

from app import App

if __name__ == "__main__":
    App().mainloop()
