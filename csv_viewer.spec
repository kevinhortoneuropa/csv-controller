# -*- mode: python ; coding: utf-8 -*-
# PyInstaller spec — CSV Viewer → single Windows .exe
#
# Build:  .\build.ps1
#         pyinstaller csv_viewer.spec

import os
import sys

import customtkinter

block_cipher = None

_ctk_dir = os.path.dirname(customtkinter.__file__)
_ctk_assets = os.path.join(_ctk_dir, "assets")

a = Analysis(
    ["main.py"],
    pathex=[os.path.abspath(SPECPATH)],
    binaries=[],
    datas=[
        (_ctk_assets, os.path.join("customtkinter", "assets")),
    ],
    hiddenimports=[
        "pandas",
        "numpy",
        "darkdetect",
        "watchdog",
        "watchdog.observers",
        "watchdog.observers.polling",
        "watchdog.observers.read_directory_changes",
        "watchdog.observers.winapi",
        "watchdog.events",
        "app",
        "config",
        "watcher",
        "core",
        "core.csv_handler",
        "core.watcher_mixin",
        "ui",
        "ui.toolbar",
        "ui.table",
        "ui.editor",
        "ui.banner",
        "ui.toast",
        "ui.statusbar",
        "ui.theme",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "matplotlib",
        "scipy",
        "pytest",
        "IPython",
        "notebook",
        "tkinter.test",
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name="CSVViewer",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,
)
