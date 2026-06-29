# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec for Eaglys GitBridge (macOS .app bundle).

Build with:  uv run pyinstaller eaglys-gitbridge.spec   (see build_app.sh)
"""
import os

# Bundle an .icns icon if one is present next to this spec.
ICON = "eaglys_gitbridge.icns"
icon_path = ICON if os.path.exists(ICON) else None
datas_list = [(ICON, ".")] if icon_path else []

a = Analysis(
    ["main.py"],            # entry point; imports eaglys_gitbridge.app:main
    pathex=["src"],         # make the src/ package layout importable
    binaries=[],
    datas=datas_list,
    hiddenimports=[
        # keyring loads its backend dynamically; pin the platform ones so the
        # frozen app can still reach the OS keychain.
        "keyring.backends.macOS",
        "keyring.backends.SecretService",
        "keyring.backends.Windows",
        "keyring.backends.chainer",
        "keyring.backends.fail",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="eaglys-gitbridge",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,             # windowed GUI app
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,          # set to "universal2" for a fat binary
    codesign_identity=None,
    entitlements_file=None,
    icon=icon_path,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="eaglys-gitbridge",
)
app = BUNDLE(
    coll,
    name="Eaglys GitBridge.app",
    icon=icon_path,
    bundle_identifier="jp.co.eaglys.gitbridge",
    info_plist={
        "NSHighResolutionCapable": True,
        "CFBundleName": "Eaglys GitBridge",
        "CFBundleDisplayName": "Eaglys GitBridge",
        "CFBundleShortVersionString": "0.1.0",
    },
)
