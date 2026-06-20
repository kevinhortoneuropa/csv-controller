"""
config.py — Global constants, colour palettes, and theme helpers.

Every other module imports `palette()` from here; nothing else should
define colours or fonts directly.
"""

import customtkinter as ctk

# ── Apply defaults once at import time ────────────────────────────────────────
ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

# ── Window geometry ────────────────────────────────────────────────────────────
WIN_WIDTH  = 1200
WIN_HEIGHT = 750
WIN_MIN_W  = 900
WIN_MIN_H  = 600

# ── Lazy-loading page size (rows per batch) ────────────────────────────────────
PAGE_SIZE = 500

# ══════════════════════════════════════════════════════════════════════════════
# Colour palettes
# ══════════════════════════════════════════════════════════════════════════════

# Dark theme — Windows 11 dark palette
DARK: dict[str, str] = {
    "bg":         "#1A1A1A",   # main window background
    "toolbar":    "#252525",   # top toolbar
    "row_even":   "#2B2B2B",   # alternating table rows
    "row_odd":    "#323232",
    "header_bg":  "#1F1F1F",   # treeview column headers
    "header_fg":  "#FFFFFF",
    "grid":       "#3A3A3A",   # subtle grid lines
    "accent":     "#0078D4",   # Windows 11 blue
    "accent_dim": "#005A9E",   # pressed / hover blue
    "text":       "#FFFFFF",
    "sub_text":   "#AAAAAA",
    "status_bg":  "#141414",   # bottom status bar
    "match_bg":   "#8B6914",   # search-highlight background (gold, high contrast)
    "match_fg":   "#FFFFFF",   # search-highlight text
    "edit_bg":    "#005A9E",   # inline cell editor background
    "edit_fg":    "#FFFFFF",   # inline cell editor text
    "new_row_bg": "#1A3A1A",   # green flash for new / changed rows
    "toast_bg":   "#2D2D2D",   # toast card background
    "banner_bg":  "#7A4500",   # file-changed banner
    "border":     "#3A3A3A",
    "entry_bg":   "#2B2B2B",
}

# Light theme
LIGHT: dict[str, str] = {
    "bg":         "#F3F3F3",
    "toolbar":    "#FFFFFF",
    "row_even":   "#FFFFFF",
    "row_odd":    "#F5F5F5",
    "header_bg":  "#E0E0E0",
    "header_fg":  "#000000",
    "grid":       "#D0D0D0",
    "accent":     "#0078D4",
    "accent_dim": "#005A9E",
    "text":       "#000000",
    "sub_text":   "#555555",
    "status_bg":  "#E5E5E5",
    "match_bg":   "#FF9500",   # orange highlight — visible on white rows
    "match_fg":   "#000000",
    "edit_bg":    "#FFFFFF",
    "edit_fg":    "#000000",
    "new_row_bg": "#D4EDDA",
    "toast_bg":   "#FFFFFF",
    "banner_bg":  "#FFF3CD",
    "border":     "#D0D0D0",
    "entry_bg":   "#FFFFFF",
}


def is_dark() -> bool:
    """True when CustomTkinter is in dark appearance mode."""
    return ctk.get_appearance_mode().lower() == "dark"


def palette() -> dict[str, str]:
    """Return the active colour palette based on the current CTk appearance mode."""
    return DARK if is_dark() else LIGHT


def banner_text_color() -> str:
    """Foreground colour for text on the file-changed banner."""
    return "#FFFFFF" if is_dark() else "#5C3A00"
