# -*- mode: python ; coding: utf-8 -*-
import os, sys
from PyInstaller.utils.hooks import collect_submodules, collect_data_files

datas = []
datas += collect_data_files("playwright")
import playwright
pw_dir = os.path.dirname(playwright.__file__)
for root, dirs, files in os.walk(os.path.join(pw_dir, "driver")):
    for f in files:
        p = os.path.join(root, f)
        rel = os.path.relpath(p, pw_dir)
        datas.append((p, os.path.join("playwright", os.path.dirname(rel))))

datas.append(("app.ico", "."))

hiddenimports = ["xhs"] + collect_submodules("playwright")

a = Analysis(
    ["app.py"],
    pathex=[os.getcwd()],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    runtime_hooks=[],
    excludes=["numpy", "pandas", "matplotlib", "scipy", "PIL", "pytest", "black",
              "tkinter.test", "test", "unittest"],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="满满去水印",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    icon="app.ico",
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name="满满去水印",
)
