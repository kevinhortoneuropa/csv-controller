"""
ui/toolbar.py — ToolbarMixin

Builds the top toolbar and owns everything that lives inside it:
  • App logo label
  • Open / Refresh / Add Row buttons
  • Search bar with live highlighting and match counter
  • Auto Refresh toggle switch
  • Dark / Light mode toggle

All methods operate on `self` (the App instance) via multiple inheritance.
"""

import customtkinter as ctk
from config import palette
from ui.theme import toggle_theme


class ToolbarMixin:
    """Mixin that builds the top toolbar and handles search + theme toggling."""

    # ── Builder ───────────────────────────────────────────────────────────────

    def _build_toolbar(self) -> None:
        """Create every widget inside the top toolbar frame."""
        pal = palette()

        # ── Outer frame ───────────────────────────────────────────────────────
        self._toolbar = ctk.CTkFrame(
            self, height=56, corner_radius=0, fg_color=pal["toolbar"]
        )
        self._toolbar.pack(side="top", fill="x")
        self._toolbar.pack_propagate(False)

        # ── App logo ──────────────────────────────────────────────────────────
        ctk.CTkLabel(
            self._toolbar,
            text="📊  CSV Viewer",
            font=ctk.CTkFont("Segoe UI", 15, "bold"),
            text_color=pal["text"],
        ).pack(side="left", padx=(14, 6), pady=8)

        self._sep(side="left")

        # ── Open File button ──────────────────────────────────────────────────
        ctk.CTkButton(
            self._toolbar,
            text="📂  Open", width=90, height=34,
            font=ctk.CTkFont("Segoe UI", 13),
            command=self.open_file,
        ).pack(side="left", padx=(6, 3), pady=10)

        # ── Refresh button (ghost style) ──────────────────────────────────────
        self._refresh_btn = ctk.CTkButton(
            self._toolbar,
            text="↻  Refresh", width=95, height=34,
            font=ctk.CTkFont("Segoe UI", 13),
            fg_color=pal["toolbar"],
            text_color=pal["text"],
            hover_color=pal["border"],
            border_width=1,
            border_color=pal["border"],
            command=self.refresh,
        )
        self._refresh_btn.pack(side="left", padx=3, pady=10)

        # ── Add Row button (accent blue) ──────────────────────────────────────
        ctk.CTkButton(
            self._toolbar,
            text="＋  Add Row", width=105, height=34,
            font=ctk.CTkFont("Segoe UI", 13),
            fg_color=pal["accent"],
            hover_color=pal["accent_dim"],
            command=self.add_row,
        ).pack(side="left", padx=3, pady=10)

        self._sep(side="left")

        # ── Search bar ────────────────────────────────────────────────────────
        self._build_search_bar()

        # ─── Right-side controls (packed right-to-left) ────────────────────────

        # Dark / Light toggle button
        self._theme_btn = ctk.CTkButton(
            self._toolbar,
            text="🌙", width=36, height=34,
            font=ctk.CTkFont("Segoe UI", 15),
            fg_color="transparent",
            text_color=pal["text"],
            hover_color=pal["border"],
            command=self._toggle_theme,
        )
        self._theme_btn.pack(side="right", padx=(0, 8))

        self._sep(side="right")

        # Auto Refresh label (pack before switch so it appears to the right of switch)
        ctk.CTkLabel(
            self._toolbar,
            text="Auto Refresh",
            font=ctk.CTkFont("Segoe UI", 12),
            text_color=pal["sub_text"],
        ).pack(side="right", padx=(0, 2))

        # Auto Refresh switch
        self._auto_switch_var = ctk.BooleanVar(value=False)
        self._auto_switch = ctk.CTkSwitch(
            self._toolbar,
            text="",
            variable=self._auto_switch_var,
            onvalue=True, offvalue=False,
            command=self._toggle_auto_refresh,
            width=46, height=22,
        )
        self._auto_switch.pack(side="right", padx=(8, 0))

    def _build_search_bar(self) -> None:
        """Add the search entry, clear button, and match-count label."""
        pal = palette()
        search_frame = ctk.CTkFrame(self._toolbar, fg_color="transparent")
        search_frame.pack(side="left", padx=4)

        # Entry
        self._search_entry = ctk.CTkEntry(
            search_frame,
            width=220, height=34,
            placeholder_text="🔍  Search…  Enter: next",
            font=ctk.CTkFont("Segoe UI", 13),
        )
        self._search_entry.pack(side="left")
        self._search_entry.bind("<KeyRelease>", self._on_search_key)
        self._search_entry.bind("<Return>", self._on_search_enter)
        self._search_entry.bind("<Shift-Return>", self._on_search_shift_enter)

        # Clear (✕) button
        ctk.CTkButton(
            search_frame,
            text="✕", width=30, height=34,
            font=ctk.CTkFont("Segoe UI", 13),
            fg_color="transparent",
            text_color=pal["sub_text"],
            hover_color=pal["border"],
            command=self._clear_search,
        ).pack(side="left", padx=(2, 0))

        # Match count label  e.g. "8 matches"
        self._match_label = ctk.CTkLabel(
            search_frame,
            text="",
            font=ctk.CTkFont("Segoe UI", 12),
            text_color=pal["sub_text"],
        )
        self._match_label.pack(side="left", padx=(6, 0))

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _sep(self, side: str = "left") -> None:
        """Insert a thin vertical separator line into the toolbar."""
        pal = palette()
        ctk.CTkFrame(
            self._toolbar, width=1, height=32, fg_color=pal["border"]
        ).pack(side=side, padx=8)

    # ── Search callbacks ──────────────────────────────────────────────────────

    def _on_search_key(self, event=None) -> None:
        """Fired on every keystroke in the search box."""
        term = self._search_entry.get()
        if term != self._search_term:
            self._search_term = term
            self.search(term)

    def _on_search_enter(self, event=None) -> None:
        """Enter: new term → first match; same term → next match (Find Next)."""
        term = self._search_entry.get()
        if term.strip() != self._search_term.strip():
            self._search_term = term
            self.search(term)
        else:
            self.goto_search_match(1)
            self._update_search_label()
        return "break"

    def _on_search_shift_enter(self, event=None) -> None:
        """Shift+Enter: previous match (Find Previous)."""
        self.goto_search_match(-1)
        self._update_search_label()
        return "break"

    def search(self, term: str) -> None:
        """Highlight matching rows (full file) via TableMixin._run_search."""
        self._run_search(term)
        self._update_search_label()

    def _update_search_label(self) -> None:
        """Refresh the match counter, e.g. '3 of 12'."""
        if not self._search_term.strip():
            self._match_label.configure(text="")
            return

        count = len(self._match_iids)
        if count == 0:
            self._match_label.configure(text="No matches")
            return

        pos = self._search_pos
        if 0 <= pos < count:
            self._match_label.configure(text=f"{pos + 1} of {count}")
        else:
            self._match_label.configure(
                text=f"{count} match{'es' if count != 1 else ''}"
            )

    def _clear_search(self) -> None:
        """Clear the search box and remove all highlights."""
        self._search_entry.delete(0, "end")
        self._search_term = ""
        self.search("")

    # ── Theme toggle ──────────────────────────────────────────────────────────

    def _toggle_theme(self) -> None:
        """Switch between Dark and Light appearance mode."""
        toggle_theme(self)

    # ── Auto Refresh toggle ───────────────────────────────────────────────────

    def _toggle_auto_refresh(self) -> None:
        """Called when the Auto Refresh switch is flipped."""
        self._auto_refresh = self._auto_switch_var.get()
        # If the user enables auto-refresh while the banner is showing, hide it
        if self._auto_refresh and self._banner_visible:
            self._hide_banner()
