"""
ui/theme.py — Central theme coordinator.

All dark/light switching flows through this module so palette updates stay
consistent and no widget receives the wrong configure() API (e.g. CTk vs tk).
"""

from __future__ import annotations

import customtkinter as ctk

from config import banner_text_color, is_dark, palette


def toggle_theme(app) -> None:
    """Flip CustomTkinter appearance mode and repaint every themed widget."""
    new_mode = "Light" if is_dark() else "Dark"
    ctk.set_appearance_mode(new_mode)
    apply_theme(app)
    app._theme_btn.configure(text="☀️" if new_mode == "Light" else "🌙")


def apply_theme(app) -> None:
    """Apply the active palette to shell widgets, table, and search highlights."""
    app._cancel_edit()
    pal = palette()
    _apply_shell(app, pal)
    app._refresh_table_theme()
    if app._search_term.strip():
        app.search(app._search_term)


def _apply_shell(app, pal: dict[str, str]) -> None:
    """Update CTk chrome (toolbar, status bar, banner, search)."""
    app._toolbar.configure(fg_color=pal["toolbar"])
    app._status_bar.configure(fg_color=pal["status_bg"])
    app._banner.configure(fg_color=pal["banner_bg"])
    app._status_label.configure(text_color=pal["sub_text"])
    app._match_label.configure(text_color=pal["sub_text"])
    app._search_entry.configure(
        fg_color=pal["entry_bg"],
        text_color=pal["text"],
        border_color=pal["border"],
    )
    app._banner_label.configure(text_color=banner_text_color())
    app._theme_btn.configure(
        text_color=pal["text"],
        hover_color=pal["border"],
    )
    app._refresh_btn.configure(
        fg_color=pal["toolbar"],
        text_color=pal["text"],
        hover_color=pal["border"],
        border_color=pal["border"],
    )
