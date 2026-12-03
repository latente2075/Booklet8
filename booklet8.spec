# -*- mode: python ; coding: utf-8 -*-

import importlib.util
from PyInstaller.utils.hooks import collect_all

datas = []
binaries = []
hiddenimports = []

# tkinterdnd2 is optional.  Including it preserves drag-and-drop support while
# the spec can still be used if that package is not installed.
if importlib.util.find_spec("tkinterdnd2") is not None:
    td_datas, td_binaries, td_hiddenimports = collect_all("tkinterdnd2")
    datas += td_datas
    binaries += td_binaries
    hiddenimports += td_hiddenimports

excludes = [
    "cv2",
    "IPython",
    "jupyter",
    "matplotlib",
    "notebook",
    "numpy",
    "pandas",
    "PyQt5",
    "PyQt6",
    "PySide2",
    "PySide6",
    "pytest",
    "scipy",
]

a = Analysis(
    ["booklet8.py"],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=excludes,
    noarchive=False,
    optimize=1,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="Booklet8",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_tracebacks=False,
)
