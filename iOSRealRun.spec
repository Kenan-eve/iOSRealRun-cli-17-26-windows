# -*- mode: python ; coding: utf-8 -*-
# iOSRealRun PyInstaller spec file
# Build: pyinstaller iOSRealRun.spec

import sys

from PyInstaller.utils.hooks import collect_all, copy_metadata

# --- Collect all of pymobiledevice3 (datas, binaries, hidden imports) ---
pymd_datas, pymd_binaries, pymd_hiddenimports = collect_all('pymobiledevice3')

# --- Collect geopy data (includes geodesic distance data files) ---
geopy_datas, geopy_binaries, geopy_hiddenimports = collect_all('geopy')

# --- Extra hidden imports that may be missed ---
extra_hiddenimports = [
    'coloredlogs',
    'yaml',
    'asyncio',
    'multiprocessing',
    'ctypes',
    'json',
    'ast',
]

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=pymd_binaries + geopy_binaries,
    datas=pymd_datas + geopy_datas + copy_metadata('readchar'),
    hiddenimports=pymd_hiddenimports + geopy_hiddenimports + extra_hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        'tkinter',
        'matplotlib',
        'numpy',
        'pandas',
        'PIL',
        'cv2',
    ],
    noarchive=False,
    optimize=0,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='iOSRealRun',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,
    disable_windowed_tracked=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='iOSRealRun',
)
