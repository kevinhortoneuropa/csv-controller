"""
ui/editor.py — EditorMixin

Handles all user interactions that mutate the data:
  • Inline cell editing (double-click → tk.Entry overlay → save on Enter/Tab/blur)
  • Row deletion  (click # column → confirmation popup → DataFrame drop + save)
  • Add Row       (append blank row → auto-scroll → open editor on first cell)

Each action writes through to self._df and calls self.save_csv() immediately,
so the file on disk is always in sync with what is displayed.
"""

import tkinter as tk

import pandas as pd
from config import palette


class EditorMixin:
    """Mixin that adds inline editing, row addition, and row deletion to App."""

    # ══════════════════════════════════════════════════════════════════════════
    # INLINE CELL EDITING
    # ══════════════════════════════════════════════════════════════════════════

    def _on_double_click(self, event) -> None:
        """Identify the double-clicked cell and open the inline editor."""
        if self._tree.identify_region(event.x, event.y) != "cell":
            return

        iid    = self._tree.identify_row(event.y)
        col_id = self._tree.identify_column(event.x)
        if not iid or not col_id:
            return

        # col_id is "#1", "#2", … — convert to 0-based column index
        col_idx = int(col_id.replace("#", "")) - 1
        if col_idx == 0:   # the row-number index column is read-only
            return

        self._start_edit(iid, col_idx)

    def _start_edit(self, iid: str, col_idx: int) -> None:
        """
        Position a tk.Entry widget over the target cell.

        Uses tk.Entry (not CTkEntry) on _table_host so theme toggles never
        break the host frame via CustomTkinter configure() routing.
        """
        self._cancel_edit()

        if not self._filepath:
            return

        values      = list(self._tree.item(iid, "values"))
        current_val = values[col_idx] if col_idx < len(values) else ""

        bbox = self._tree.bbox(iid, self._col_ids[col_idx])
        if not bbox:
            return
        x, y, w, h = bbox
        edit_w = max(w, 80)
        edit_h = max(h, 28)

        pal = palette()
        entry = tk.Entry(
            self._table_host,
            font=("Segoe UI", 12),
            bg=pal["edit_bg"],
            fg=pal["edit_fg"],
            insertbackground=pal["edit_fg"],
            relief="solid",
            bd=1,
            highlightthickness=1,
            highlightcolor=pal["accent"],
            highlightbackground=pal["accent"],
        )
        entry.insert(0, current_val)
        entry.select_range(0, "end")

        # bbox is relative to treeview; convert to _table_host coordinates
        entry.place(
            x=self._tree.winfo_x() + x,
            y=self._tree.winfo_y() + y,
            width=edit_w,
            height=edit_h,
        )
        entry.lift()
        entry.focus_set()

        self._edit_widget = entry
        self._edit_iid    = iid
        self._edit_col    = col_idx

        entry.bind("<Return>",   lambda _: self._commit_edit())
        entry.bind("<Escape>",   lambda _: self._cancel_edit())
        entry.bind("<Tab>",      self._tab_next_cell)
        entry.bind(
            "<FocusOut>",
            lambda _: self._schedule_commit_edit(),
        )

    def _schedule_commit_edit(self) -> None:
        """Commit on blur after a short delay; cancellable if editor is closed."""
        self._cancel_scheduled_commit()
        self._edit_after_id = self.after(100, self._commit_edit)

    def _cancel_scheduled_commit(self) -> None:
        if self._edit_after_id is not None:
            try:
                self.after_cancel(self._edit_after_id)
            except Exception:
                pass
            self._edit_after_id = None

    def _commit_edit(self) -> None:
        """
        Write the edited value back to self._df and persist to disk.
        Updates the Treeview cell in-place (no full re-render) then flashes green.
        """
        self._cancel_scheduled_commit()

        if self._edit_widget is None:
            return

        if not self._edit_widget.winfo_exists():
            self._cancel_edit()
            return

        new_val = self._edit_widget.get()
        iid     = self._edit_iid
        col_idx = self._edit_col

        if iid is None or col_idx is None:
            self._cancel_edit()
            return

        df_row = int(iid)
        df_col = col_idx - 1

        if df_row < len(self._df) and df_col < len(self._df.columns):
            self._df.iat[df_row, df_col] = new_val
            self.save_csv()

            values          = list(self._tree.item(iid, "values"))
            values[col_idx] = new_val
            self._tree.item(iid, values=values)

            self._flash_row(iid)
            self.show_toast("✅  Changes saved")

        self._cancel_edit()

    def _cancel_edit(self) -> None:
        """Destroy the inline editor widget without saving any changes."""
        self._cancel_scheduled_commit()
        if self._edit_widget:
            try:
                if self._edit_widget.winfo_exists():
                    self._edit_widget.destroy()
            except tk.TclError:
                pass
            self._edit_widget = None
            self._edit_iid    = None
            self._edit_col    = None

    def _tab_next_cell(self, event) -> None:
        """Tab key: commit the current cell and immediately open the next one."""
        iid = self._edit_iid
        col = self._edit_col
        self._commit_edit()
        if iid and col is not None:
            next_col = col + 1
            if next_col < len(self._col_ids):
                self.after(50, lambda: self._start_edit(iid, next_col))

    def _flash_row(self, iid: str) -> None:
        """Flash a row briefly to confirm a successful cell save."""
        if not self._tree.exists(iid):
            return
        idx         = int(iid)
        restore_tag = "even" if idx % 2 == 0 else "odd"
        self._tree.item(iid, tags=("new_row",))
        self.after(
            600,
            lambda: self._restore_row_tag_after_flash(iid, restore_tag),
        )

    def _restore_row_tag_after_flash(self, iid: str, restore_tag: str) -> None:
        if not self._tree.exists(iid):
            return
        if iid in self._match_iids:
            self._tree.item(iid, tags=("match",))
        else:
            self._tree.item(iid, tags=(restore_tag,))

    # ══════════════════════════════════════════════════════════════════════════
    # ROW DELETION
    # ══════════════════════════════════════════════════════════════════════════

    def _on_click(self, event) -> None:
        """
        Single-click handler: if the user clicked the index '#' column,
        show the delete-confirmation popup.
        """
        if self._tree.identify_region(event.x, event.y) != "cell":
            return
        if self._tree.identify_column(event.x) != "#1":
            return
        iid = self._tree.identify_row(event.y)
        if iid:
            self._confirm_delete(iid, event.x_root, event.y_root)

    def _on_mouse_motion(self, event) -> None:
        """Show a pointer cursor when hovering over the deletable index column."""
        col_id = self._tree.identify_column(event.x)
        region = self._tree.identify_region(event.x, event.y)
        cursor = "hand2" if (region == "cell" and col_id == "#1") else ""
        self._tree.configure(cursor=cursor)

    def _dismiss_delete_popup(self) -> None:
        """Close the delete-confirm popup without touching destroyed Tcl paths."""
        popup = self._delete_popup
        self._delete_popup = None
        if popup is None:
            return
        try:
            if popup.winfo_exists():
                popup.destroy()
        except tk.TclError:
            pass

    def _confirm_delete(self, iid: str, root_x: int, root_y: int) -> None:
        """
        Show a small borderless tk popup to confirm deletion.

        Uses tk.Toplevel (not CTkToplevel) so Windows titlebar callbacks are not
        scheduled after the window is destroyed — that caused 'bad window path'.
        """
        self._dismiss_delete_popup()

        row_num = self._tree.item(iid, "values")[0]
        pal     = palette()

        popup = tk.Toplevel(self)
        self._delete_popup = popup
        popup.overrideredirect(True)
        popup.attributes("-topmost", True)
        popup.geometry(f"230x80+{root_x - 20}+{root_y - 20}")
        popup.resizable(False, False)
        popup.configure(bg=pal["toast_bg"])

        tk.Label(
            popup,
            text=f"Delete row {row_num}?",
            font=("Segoe UI", 13),
            bg=pal["toast_bg"],
            fg=pal["text"],
        ).pack(pady=(10, 6))

        btn_row = tk.Frame(popup, bg=pal["toast_bg"])
        btn_row.pack()

        def do_delete() -> None:
            self._dismiss_delete_popup()
            self.delete_row(iid)

        tk.Button(
            btn_row,
            text="Yes",
            width=8,
            font=("Segoe UI", 11),
            bg="#C42B1C",
            fg="#FFFFFF",
            activebackground="#A52019",
            activeforeground="#FFFFFF",
            relief="flat",
            command=do_delete,
        ).pack(side="left", padx=6)

        tk.Button(
            btn_row,
            text="No",
            width=8,
            font=("Segoe UI", 11),
            bg=pal["toolbar"],
            fg=pal["text"],
            activebackground=pal["border"],
            activeforeground=pal["text"],
            relief="flat",
            command=self._dismiss_delete_popup,
        ).pack(side="left")

        popup.bind("<Escape>", lambda _: self._dismiss_delete_popup())
        popup.protocol("WM_DELETE_WINDOW", self._dismiss_delete_popup)
        popup.focus_force()

    def delete_row(self, iid: str) -> None:
        """Drop the row from self._df, save, and update the tree in-place."""
        self._dismiss_delete_popup()
        df_row = int(iid)
        if df_row < 0 or df_row >= len(self._df):
            return

        row_num = df_row + 1
        self._df = self._df.drop(index=df_row).reset_index(drop=True)
        self.save_csv()
        self.remove_row_from_tree(df_row)
        self._update_status()
        self.show_toast(f"✅  Row {row_num} deleted")

    # ══════════════════════════════════════════════════════════════════════════
    # ADD ROW
    # ══════════════════════════════════════════════════════════════════════════

    def add_row(self) -> None:
        """Append a blank row, scroll to it, and open the first data cell for editing."""
        self._dismiss_delete_popup()
        if not self._filepath:
            self.show_toast("⚠️  Open a CSV file first", warning=True)
            return

        blank   = {col: "" for col in self._df.columns}
        new_row = pd.DataFrame([blank])
        self._df = pd.concat([self._df, new_row], ignore_index=True)

        idx    = len(self._df) - 1
        values = [str(idx + 1)] + [""] * len(self._df.columns)
        tag    = "even" if idx % 2 == 0 else "odd"
        iid    = str(idx)
        self._tree.insert("", "end", iid=iid, values=values, tags=(tag,))
        self._loaded_rows = idx + 1

        self._tree.see(iid)
        self._tree.selection_set(iid)

        self.after(50, lambda: self._start_edit(iid, 1))
        self._update_status()
        self.show_toast("✅  Row added")
