# -*- mode: python ; coding: utf-8 -*-
# PyInstaller configuration, used by build.py. Produces a single-file dist/UUC.exe.
from pathlib import Path
from runpy import run_path
from time import time_ns

ROOT = Path(SPECPATH)
SRC = ROOT / "src"
PKG = SRC / "useful_utilities_collection"

a = Analysis(
    [str(PKG / "main.py")],
    pathex=[str(SRC)],
    datas=[
        # app.py resolves assets relative to sys._MEIPASS,
        # translation.py resolves languages relative to its package.
        (str(PKG / "assets"), "assets"),
        (str(PKG / "languages"), "useful_utilities_collection/languages"),
    ],
    # pynput selects its platform backend dynamically.
    hiddenimports=["pynput.mouse._win32", "pynput.keyboard._win32"],
    excludes=["tkinter"],
)

pyz = PYZ(a.pure)

# FILETIME counts 100 ns ticks since 1601. Generate metadata even for direct PyInstaller builds.
release = run_path(str(PKG / "version.py"))
filetime = time_ns() // 100 + 116444736000000000
version_file = ROOT / "version_info.txt"
version_file.write_text(release["generate_version_info_txt"](filetime), encoding="utf-8")

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name=release["__internal_name__"],
    console=False,
    upx=False,
    icon=str(PKG / "assets" / "icon.ico"),
    version=str(version_file),
)
