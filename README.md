# CSV Viewer

A modern Windows 11-styled CSV editor built with **CustomTkinter**, **pandas**, and **watchdog**.

## Features

| Feature | Details |
|---|---|
| **Open & Refresh** | File picker filtered to `.csv`, manual reload with ↻ button or `Ctrl+O` |
| **Inline editing** | Double-click any cell → CTkEntry overlay → Enter/Tab/click-out to save |
| **Add Row** | Appends blank row, scrolls to it, auto-enters edit mode on first cell |
| **Delete Row** | Click the `#` index column → confirmation popup → deletes & saves |
| **Live Search** | `Ctrl+F` or toolbar search bar; highlights all matching rows yellow; shows match count |
| **File Watching** | watchdog monitors the open file in a background thread |
| **Auto Refresh** | Toggle: ON = silent reload + green flash on new rows; OFF = orange banner |
| **Toast notifications** | Bottom-right slide-up toasts for save, delete, add, errors |
| **Dark / Light mode** | Toggle with 🌙/☀️ button; full palette swap including Treeview |
| **Status bar** | Filename, row/column count, last-refreshed timestamp |
| **Large file support** | Lazy-loading pages of 500 rows; loads more as you scroll |

## Keyboard Shortcuts

| Key | Action |
|---|---|
| `Ctrl+O` | Open file |
| `Ctrl+F` | Focus search bar |
| `Escape` | Cancel inline edit / clear search |
| `Enter` | Commit cell edit |
| `Tab` | Commit cell edit and move to next column |
| `Double-click` | Begin inline cell edit |
| Click `#` column | Delete row (with confirmation) |

## Requirements

```
customtkinter>=5.2.2
pandas>=2.0.0
watchdog>=6.0.0
```

Install:
```powershell
pip install -r requirements.txt
```

## Run

```powershell
python main.py
```

A sample dataset is included: `sample_data.csv` — open it to try all features immediately.

## Build Windows executable (single .exe)

PyInstaller bundles Python, Tk, pandas, CustomTkinter assets, and required DLLs into one file.

```powershell
# One-time: install build tools
.\venv\Scripts\pip install -r requirements.txt -r requirements-build.txt

# Build
.\build.ps1
```

Output: `dist\CSVViewer.exe` (~33 MB). No separate Python install needed on the target PC.

DLLs (e.g. `python314.dll`, numpy/pandas libs, Tcl/Tk) are embedded in the exe and extracted to a temp folder when the app runs. Distribute only `CSVViewer.exe`.

To rebuild manually:

```powershell
.\venv\Scripts\pyinstaller.exe --noconfirm --clean csv_viewer.spec
```

## Architecture

Single `App` class extending `ctk.CTk`. Key methods:

| Method | Purpose |
|---|---|
| `load_csv()` | Read file → `self._df`, call `render_table()` |
| `render_table(old_iids)` | Rebuild Treeview columns/rows from `self._df`; flash new rows green |
| `save_csv()` | Write `self._df` back to disk via pandas |
| `search(term)` | Tag matching rows with `"match"` style |
| `add_row()` | Concat blank row, insert into Treeview, enter edit mode |
| `delete_row(iid)` | Drop from DataFrame, save, re-render |
| `start_watcher(path)` | Spawn watchdog Observer on file's directory |
| `stop_watcher()` | Cleanly stop and join observer thread |
| `_reload_with_flash()` | Silent auto-refresh with green-flash on new rows |
| `show_toast(msg)` | Animate slide-up toast in bottom-right corner |
| `_show_banner()` | Slide-down file-changed warning banner |
