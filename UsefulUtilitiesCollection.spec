# -*- mode: python ; coding: utf-8 -*-
# PyInstaller configuration, used by build.py. Produces a single-file dist/UUC.exe.
from pathlib import Path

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

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="UUC",
    console=False,
    upx=False,
    icon=str(PKG / "assets" / "icon.ico"),
    version=str(ROOT / "version_info.txt"),
)
