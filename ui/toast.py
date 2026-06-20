"""
ui/toast.py — ToastMixin

Displays brief slide-up notification toasts in the bottom-right corner.

Each toast is a small CTkFrame with a label, animated into and out of view
using place() with absolute coordinates and self.after() for frame-by-frame
motion.  Multiple concurrent toasts are stacked vertically.
"""

import customtkinter as ctk
from config import palette


class ToastMixin:
    """Mixin that adds animated toast notifications to App."""

    # Pixels between stacked toasts
    TOAST_STACK_GAP: int = 48
    # Pixels from the right edge of the window
    TOAST_RIGHT_PAD: int = 16
    # Toast width in pixels
    TOAST_WIDTH: int = 260
    # Toast height in pixels
    TOAST_HEIGHT: int = 38
    # Duration the toast remains fully visible (milliseconds)
    TOAST_VISIBLE_MS: int = 2500
    # Pixels moved per animation frame
    ANIM_STEP: int = 6
    # Milliseconds between frames
    ANIM_DELAY: int = 10

    # ── Public API ────────────────────────────────────────────────────────────

    def show_toast(self, message: str, warning: bool = False) -> None:
        """
        Display a toast notification.

        Parameters
        ----------
        message : str
            Text to show inside the toast (emoji-prefixed messages look great).
        warning : bool
            If True, the border and text are rendered in amber instead of blue/white.
        """
        pal         = palette()
        stack_offset = self._pending_toasts * self.TOAST_STACK_GAP
        self._pending_toasts += 1

        # ── Build the toast card ───────────────────────────────────────────────
        border_color = "#E8A400" if warning else "#0078D4"
        msg_color    = "#E8A400" if warning else pal["text"]

        toast = ctk.CTkFrame(
            self,
            width=self.TOAST_WIDTH,
            height=self.TOAST_HEIGHT,
            corner_radius=8,
            fg_color=pal["toast_bg"],
            border_width=1,
            border_color=border_color,
        )
        ctk.CTkLabel(
            toast,
            text=message,
            font=ctk.CTkFont("Segoe UI", 12),
            text_color=msg_color,
        ).place(relx=0.5, rely=0.5, anchor="center")

        # ── Initial position: just below the window bottom ─────────────────────
        start_y  = self.winfo_height() + 10
        target_y = self.winfo_height() - 56 - stack_offset
        toast_x  = self.winfo_width() - self.TOAST_WIDTH - self.TOAST_RIGHT_PAD

        toast.place(x=toast_x, y=start_y)
        self._animate_toast_in(toast, start_y, target_y)

        # Auto-remove after TOAST_VISIBLE_MS
        self.after(self.TOAST_VISIBLE_MS, lambda: self._remove_toast(toast))

    # ── Animation helpers ─────────────────────────────────────────────────────

    def _animate_toast_in(self, toast, current_y: int, target_y: int) -> None:
        """Move the toast upward one step per frame until it reaches target_y."""
        if current_y <= target_y:
            toast.place(y=target_y)
            return
        next_y = max(current_y - self.ANIM_STEP, target_y)
        toast.place(y=next_y)
        self.after(self.ANIM_DELAY, lambda: self._animate_toast_in(toast, next_y, target_y))

    def _remove_toast(self, toast) -> None:
        """Begin sliding the toast downward off-screen."""
        try:
            current_y = toast.winfo_y()
            target_y  = self.winfo_height() + 10
            self._animate_toast_out(toast, current_y, target_y)
        except Exception:
            self._pending_toasts = max(0, self._pending_toasts - 1)

    def _animate_toast_out(self, toast, current_y: int, target_y: int) -> None:
        """Move the toast downward one step per frame, then destroy it."""
        if current_y >= target_y:
            try:
                toast.destroy()
            except Exception:
                pass
            self._pending_toasts = max(0, self._pending_toasts - 1)
            return
        next_y = min(current_y + self.ANIM_STEP, target_y)
        try:
            toast.place(y=next_y)
            self.after(self.ANIM_DELAY,
                       lambda: self._animate_toast_out(toast, next_y, target_y))
        except Exception:
            self._pending_toasts = max(0, self._pending_toasts - 1)
