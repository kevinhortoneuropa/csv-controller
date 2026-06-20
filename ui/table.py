"""
ui/table.py — TableMixin

Responsible for everything related to displaying CSV data:
  • Building the CTkFrame + tk.Frame container
  • Configuring ttk.Style to match the active colour theme
  • Creating the Treeview + scrollbars
  • Rendering/rebuilding columns and rows from self._df
  • Lazy-loading (pagination) on scroll

Search highlighting lives in ToolbarMixin.search() but calls render_table()
defined here, so the two are loosely coupled through self._search_term.
"""

import tkinter as tk
from tkinter import ttk

import customtkinter as ctk
from config import PAGE_SIZE, palette


class TableMixin:
    """Mixin that owns the main data-table area of the window."""

    # ── Builder ───────────────────────────────────────────────────────────────

    def _build_table_area(self) -> None:
        """Create the outer CTkFrame, inner tk.Frame, apply style, and create Treeview."""
        pal = palette()

        # Outer frame (CTk — follows dark/light bg)
        self._table_frame = ctk.CTkFrame(
            self, corner_radius=0, fg_color=pal["bg"]
        )
        self._table_frame.pack(side="top", fill="both", expand=True)

        # Plain tk host — ttk only; never parent CTk widgets here (breaks configure)
        self._table_host = tk.Frame(self._table_frame, bg=pal["bg"])
        self._table_host.pack(fill="both", expand=True)

        self._apply_treeview_style()
        self._create_treeview()

    def _apply_treeview_style(self) -> None:
        """
        Configure ttk.Style so the Treeview matches the active colour palette.
        Called once on build and again whenever the theme is toggled.
        """
        pal   = palette()
        style = ttk.Style()
        style.theme_use("clam")   # "clam" supports background overrides

        # ── Rows ──────────────────────────────────────────────────────────────
        style.configure(
            "CSV.Treeview",
            background=pal["row_even"],
            foreground=pal["text"],
            fieldbackground=pal["row_even"],
            rowheight=32,
            borderwidth=0,
            relief="flat",
            font=("Segoe UI", 12),
        )
        # Only map the selected state — !selected overrides row tags on Windows
        # and makes search highlights invisible.
        style.map(
            "CSV.Treeview",
            background=[("selected", pal["accent"])],
            foreground=[("selected", "#FFFFFF")],
        )

        # ── Column headers ────────────────────────────────────────────────────
        style.configure(
            "CSV.Treeview.Heading",
            background=pal["header_bg"],
            foreground=pal["header_fg"],
            font=("Segoe UI", 12, "bold"),
            relief="flat",
            borderwidth=0,
        )
        style.map(
            "CSV.Treeview.Heading",
            background=[("active", pal["accent_dim"])],
            foreground=[("active", pal["header_fg"])],
        )

        # ── Scrollbars ────────────────────────────────────────────────────────
        for orient in ("Vertical", "Horizontal"):
            style.configure(
                f"{orient}.TScrollbar",
                background=pal["toolbar"],
                troughcolor=pal["bg"],
                borderwidth=0,
                arrowcolor=pal["text"],
            )

    def _configure_tree_tags(self) -> None:
        """Define or update Treeview row tag colours from the active palette."""
        pal = palette()
        self._tree.tag_configure(
            "odd", background=pal["row_odd"], foreground=pal["text"]
        )
        self._tree.tag_configure(
            "even", background=pal["row_even"], foreground=pal["text"]
        )
        self._tree.tag_configure(
            "match", background=pal["match_bg"], foreground=pal["match_fg"]
        )
        self._tree.tag_configure(
            "new_row", background=pal["new_row_bg"], foreground=pal["text"]
        )
        self._raise_tree_tag("match")

    def _raise_tree_tag(self, tag: str) -> None:
        """Raise tag z-order (Tcl API; not exposed on Treeview in Python 3.14)."""
        try:
            self._tree.tk.call(self._tree._w, "tag", "raise", tag)
        except tk.TclError:
            pass

    def _reapply_row_tags(self) -> None:
        """Re-assign row tags so ttk repaints with the current palette (Windows)."""
        match_set = set(self._match_iids)
        for iid in self._tree.get_children():
            if iid in match_set:
                tag = "match"
            elif iid in self._new_row_iids:
                tag = "new_row"
            else:
                idx = int(iid)
                tag = "even" if idx % 2 == 0 else "odd"
            self._tree.item(iid, tags=(tag,))

    def _create_treeview(self) -> None:
        """Instantiate the Treeview widget and both scrollbars, wire them together."""
        pal = palette()

        # Scrollbars (pack before tree so they stay at the edges)
        self._vsb = ttk.Scrollbar(self._table_host, orient="vertical")
        self._vsb.pack(side="right", fill="y")

        self._hsb = ttk.Scrollbar(self._table_host, orient="horizontal")
        self._hsb.pack(side="bottom", fill="x")

        # Treeview
        self._tree = ttk.Treeview(
            self._table_host,
            style="CSV.Treeview",
            selectmode="extended",
            yscrollcommand=self._vsb.set,
            xscrollcommand=self._hsb.set,
            show="headings",   # hide the hidden root column
        )
        self._tree.pack(side="left", fill="both", expand=True)

        self._vsb.config(command=self._tree.yview)
        self._hsb.config(command=self._tree.xview)

        self._configure_tree_tags()

        # ── Event bindings ────────────────────────────────────────────────────
        self._tree.bind("<Double-1>",     self._on_double_click)   # inline edit
        self._tree.bind("<ButtonPress-1>", self._on_click)          # delete via # col
        self._tree.bind("<Motion>",        self._on_mouse_motion)   # cursor change

        # Lazy-load triggers
        self._vsb.bind("<ButtonRelease-1>", self._check_load_more)
        self._tree.bind("<MouseWheel>",      self._on_mousewheel)

    # ── Rendering ─────────────────────────────────────────────────────────────

    def _capture_scroll_state(self) -> dict:
        """Snapshot vertical/horizontal scroll and how many rows were loaded."""
        return {
            "yview":       self._tree.yview(),
            "xview":       self._tree.xview(),
            "loaded_rows": self._loaded_rows,
        }

    def _apply_scroll_state(self, scroll: dict) -> None:
        """Restore scroll after a reload; load enough rows to reach prior depth."""
        if self._df.empty or not scroll:
            return
        target = min(scroll["loaded_rows"], len(self._df))
        while self._loaded_rows < target:
            self._load_page()
        self._tree.yview_moveto(scroll["yview"][0])
        self._tree.xview_moveto(scroll["xview"][0])

    def render_table(
        self,
        old_iids: set | None = None,
        *,
        preserve_scroll: bool = False,
    ) -> None:
        """
        Rebuild the Treeview columns and rows from self._df.

        Parameters
        ----------
        old_iids : set, optional
            If given, any row whose iid is NOT in this set is treated as new
            and will be flashed green for 2 seconds.
        preserve_scroll : bool
            When True, reload as many row pages as before and restore y/x scroll.
        """
        scroll = (
            self._capture_scroll_state()
            if preserve_scroll and hasattr(self, "_tree")
            else None
        )
        self._cancel_edit()

        self._tree.delete(*self._tree.get_children())

        if self._df.empty:
            self._loaded_rows = 0
            return

        cols = ["#"] + list(self._df.columns)
        self._col_ids = cols
        self._tree.configure(columns=cols)

        self._tree.heading("#", text="#", anchor="center")
        self._tree.column("#", width=52, minwidth=52, stretch=False, anchor="center")

        for col in self._df.columns:
            header     = str(col)
            sample     = self._df[col].astype(str).head(50).tolist()
            max_chars  = max((len(v) for v in sample), default=0)
            max_chars  = max(max_chars, len(header))
            col_width  = min(max(max_chars * 9, 80), 320)
            self._tree.heading(col, text=header, anchor="w")
            self._tree.column(col, width=col_width, minwidth=60, anchor="w")

        self._loaded_rows = 0
        if scroll:
            target = min(scroll["loaded_rows"], len(self._df))
            while self._loaded_rows < target:
                self._load_page(old_iids=old_iids)
        else:
            self._load_page(old_iids=old_iids)

        if self._search_term:
            self._run_search(self._search_term)
            self._update_search_label()

        if scroll:
            self.after_idle(lambda s=scroll: self._apply_scroll_state(s))

    def _load_page(self, old_iids: set | None = None) -> None:
        """
        Insert the next batch of rows (up to PAGE_SIZE) into the Treeview.
        Rows absent from *old_iids* are tagged 'new_row' and cleared after 2 s.
        """
        start = self._loaded_rows
        end   = min(start + PAGE_SIZE, len(self._df))

        for idx in range(start, end):
            row    = self._df.iloc[idx]
            values = [str(idx + 1)] + [str(v) for v in row]
            tag    = "even" if idx % 2 == 0 else "odd"
            iid    = str(idx)

            self._tree.insert("", "end", iid=iid, values=values, tags=(tag,))

            # Flash new rows green when auto-reloading
            if old_iids is not None and iid not in old_iids:
                self._tree.item(iid, tags=("new_row",))
                self._new_row_iids.add(iid)
                self.after(2000, lambda i=iid, t=tag: self._clear_new_row_flash(i, t))

        self._loaded_rows = end

    def _find_match_row_indices(self, term: str) -> list[int]:
        """Return dataframe row indices whose cells contain *term* (case-insensitive)."""
        term_lower = term.strip().lower()
        if not term_lower or self._df.empty:
            return []

        mask = (
            self._df.astype(str)
            .apply(
                lambda col: col.str.lower().str.contains(
                    term_lower, regex=False, na=False
                )
            )
            .any(axis=1)
        )
        return mask[mask].index.astype(int).tolist()

    def _ensure_rows_loaded_through(self, max_index: int) -> None:
        """Lazy-load pages until row *max_index* exists in the tree."""
        target = min(max_index + 1, len(self._df))
        while self._loaded_rows < target:
            self._load_page()

    def _run_search(self, term: str) -> int:
        """
        Highlight every matching row in the full dataset (not only loaded pages).
        Returns the number of visible matches in the tree.
        """
        for iid in self._match_iids:
            if self._tree.exists(iid):
                idx = int(iid)
                self._tree.item(
                    iid, tags=("even" if idx % 2 == 0 else "odd",)
                )
        self._match_iids = []
        self._search_pos = -1

        term = term.strip()
        if not term:
            return 0

        indices = self._find_match_row_indices(term)
        if not indices:
            return 0

        self._ensure_rows_loaded_through(max(indices))
        self._configure_tree_tags()
        self._raise_tree_tag("match")

        matches: list[str] = []
        for idx in indices:
            iid = str(idx)
            if self._tree.exists(iid):
                self._tree.item(iid, tags=("match",))
                matches.append(iid)

        self._match_iids = matches
        self._search_pos = 0 if matches else -1
        if matches:
            self._focus_search_match_at(0)
        return len(matches)

    def _focus_search_match_at(self, pos: int) -> None:
        """Scroll to match *pos*, select the row, and keep it in view."""
        if not self._match_iids or pos < 0 or pos >= len(self._match_iids):
            return

        self._search_pos = pos
        iid = self._match_iids[pos]
        idx = int(iid)

        self._ensure_rows_loaded_through(idx)
        if not self._tree.exists(iid):
            return

        self._tree.selection_set(iid)
        self._tree.focus(iid)
        self._tree.see(iid)

    def goto_search_match(self, direction: int = 1) -> None:
        """
        Move to the next (direction=1) or previous (direction=-1) search hit.
        Wraps around at the ends, like Find Next in most editors.
        """
        term = self._search_term.strip()
        if not term:
            return

        if not self._match_iids:
            if self._run_search(term) == 0:
                return

        count = len(self._match_iids)
        if count == 0:
            return

        if self._search_pos < 0:
            next_pos = 0
        else:
            next_pos = (self._search_pos + direction) % count

        self._focus_search_match_at(next_pos)
        if hasattr(self, "_update_search_label"):
            self._update_search_label()

    def _row_tag(self, idx: int) -> str:
        """Alternating row tag; preserves search highlight when applicable."""
        iid = str(idx)
        if iid in self._match_iids:
            return "match"
        return "even" if idx % 2 == 0 else "odd"

    def _shift_iid_set_after_delete(self, attr: str, deleted_row: int) -> None:
        """Decrement tree iids above *deleted_row* in a stored iid collection."""
        items = getattr(self, attr)
        if isinstance(items, set):
            updated = set()
            for iid in items:
                idx = int(iid)
                if idx < deleted_row:
                    updated.add(iid)
                elif idx > deleted_row:
                    updated.add(str(idx - 1))
            setattr(self, attr, updated)
        else:
            updated = []
            for iid in items:
                idx = int(iid)
                if idx == deleted_row:
                    continue
                updated.append(iid if idx < deleted_row else str(idx - 1))
            setattr(self, attr, updated)

    def remove_row_from_tree(self, df_row: int) -> None:
        """
        Remove one row in-place (no full render_table).

        Updates tree iids/values for rows below the deletion and keeps lazy-load
        depth, optionally loading one replacement row at the bottom.
        """
        iid = str(df_row)
        if not self._tree.exists(iid):
            return

        self._cancel_edit()
        self._tree.delete(iid)
        self._loaded_rows = max(0, self._loaded_rows - 1)

        self._shift_iid_set_after_delete("_match_iids", df_row)
        self._shift_iid_set_after_delete("_new_row_iids", df_row)

        for old_iid in sorted(
            (x for x in self._tree.get_children() if int(x) > df_row),
            key=int,
        ):
            self._tree.delete(old_iid)

        for new_idx in range(df_row, self._loaded_rows):
            row    = self._df.iloc[new_idx]
            values = [str(new_idx + 1)] + [str(v) for v in row]
            self._tree.insert(
                "",
                new_idx,
                iid=str(new_idx),
                values=values,
                tags=(self._row_tag(new_idx),),
            )

        if self._loaded_rows < len(self._df):
            self._load_page()

        if self._search_term:
            self._run_search(self._search_term)
            self._update_search_label()

    def _clear_new_row_flash(self, iid: str, original_tag: str) -> None:
        """Restore a row's normal alternating colour after the green flash expires."""
        if iid in self._new_row_iids and self._tree.exists(iid):
            if iid in self._match_iids:
                self._tree.item(iid, tags=("match",))
            else:
                self._tree.item(iid, tags=(original_tag,))
            self._new_row_iids.discard(iid)

    # ── Lazy-loading scroll helpers ───────────────────────────────────────────

    def _check_load_more(self, event=None) -> None:
        """Load the next page when the user scrolls past 85 % of loaded rows."""
        if self._loaded_rows >= len(self._df):
            return
        if not self._tree.get_children():
            return
        if self._tree.yview()[1] > 0.85:
            self._load_page()

    def _on_mousewheel(self, event) -> None:
        """Smooth mousewheel scroll and trigger lazy-load check."""
        self._tree.yview_scroll(int(-1 * (event.delta / 120)), "units")
        self._check_load_more()

    # ── Theme refresh ─────────────────────────────────────────────────────────

    def _refresh_table_theme(self) -> None:
        """
        Re-apply ttk styles and row tags after a dark/light toggle.
        Only touches tk/ttk APIs on _table_host (no CTk children there).
        """
        if not hasattr(self, "_tree") or not self._tree.winfo_exists():
            return

        pal = palette()
        self._apply_treeview_style()
        self._table_frame.configure(fg_color=pal["bg"])
        host = getattr(self, "_table_host", None)
        if isinstance(host, tk.Frame) and host.winfo_exists():
            host.configure(background=pal["bg"])

        self._tree.configure(style="CSV.Treeview")
        self._configure_tree_tags()
        self._reapply_row_tags()
        self._tree.update_idletasks()
