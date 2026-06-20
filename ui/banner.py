"""
ui/banner.py — BannerMixin

Manages the slide-down warning banner that appears below the toolbar
when Auto Refresh is OFF and the watched CSV file changes on disk.

Animation is frame-by-frame: the banner CTkFrame's height is incremented
or decremented in small steps via self.after() until it reaches its target.
"""

import customtkinter as ctk
from config import banner_text_color, palette


class BannerMixin:
    """Mixin that adds the file-changed notification banner to App."""

    # Height of the fully expanded banner in pixels
    BANNER_HEIGHT: int = 40
    # Pixels added/removed per animation frame
    ANIM_STEP: int = 4
    # Milliseconds between animation frames
    ANIM_DELAY: int = 8

    # ── Builder ───────────────────────────────────────────────────────────────

    def _build_banner(self) -> None:
        """
        Create the banner frame (starts collapsed at height=0) and its contents.
        The banner is packed between the toolbar and the table area.
        """
        pal = palette()

        self._banner = ctk.CTkFrame(
            self, height=0, corner_radius=0, fg_color=pal["banner_bg"]
        )
        self._banner.pack(side="top", fill="x")
        self._banner.pack_propagate(False)   # prevent children from resizing frame

        # Centre-aligned inner row
        inner = ctk.CTkFrame(self._banner, fg_color="transparent")
        inner.place(relx=0.5, rely=0.5, anchor="center")

        # Warning label
        self._banner_label = ctk.CTkLabel(
            inner,
            text="⚠️  File has been updated on disk",
            font=ctk.CTkFont("Segoe UI", 13, "bold"),
            text_color=banner_text_color(),
        )
        self._banner_label.pack(side="left", padx=(0, 12))

        # "Refresh now" action button
        ctk.CTkButton(
            inner,
            text="Refresh now", width=110, height=28,
            font=ctk.CTkFont("Segoe UI", 12),
            command=self._banner_refresh,
        ).pack(side="left")

        # Dismiss button
        ctk.CTkButton(
            inner,
            text="✕", width=28, height=28,
            font=ctk.CTkFont("Segoe UI", 12),
            fg_color="transparent",
            hover_color=pal["border"],
            command=self._hide_banner,
        ).pack(side="left", padx=(6, 0))

    # ── Show / hide ───────────────────────────────────────────────────────────

    def _show_banner(self) -> None:
        """Slide the banner down to BANNER_HEIGHT if not already visible."""
        if self._banner_visible:
            return
        self._banner_visible = True
        self._animate_banner(current_h=0, target_h=self.BANNER_HEIGHT)

    def _hide_banner(self) -> None:
        """Slide the banner back up to height 0."""
        self._banner_visible = False
        self._animate_banner_close(current_h=self.BANNER_HEIGHT, target_h=0)

    # ── Slide-down animation ──────────────────────────────────────────────────

    def _animate_banner(self, current_h: int, target_h: int) -> None:
        """Grow the banner frame one step at a time until it reaches target_h."""
        if current_h >= target_h:
            self._banner.configure(height=target_h)
            return
        next_h = min(current_h + self.ANIM_STEP, target_h)
        self._banner.configure(height=next_h)
        self.after(self.ANIM_DELAY, lambda: self._animate_banner(next_h, target_h))

    # ── Slide-up animation ────────────────────────────────────────────────────

    def _animate_banner_close(self, current_h: int, target_h: int) -> None:
        """Shrink the banner frame one step at a time until it reaches 0."""
        if current_h <= target_h:
            self._banner.configure(height=0)
            return
        next_h = max(current_h - self.ANIM_STEP, target_h)
        self._banner.configure(height=next_h)
        self.after(self.ANIM_DELAY, lambda: self._animate_banner_close(next_h, target_h))

    # ── Banner button callback ────────────────────────────────────────────────

    def _banner_refresh(self) -> None:
        """Hide the banner then trigger a full CSV reload."""
        self._hide_banner()
        self.refresh()
