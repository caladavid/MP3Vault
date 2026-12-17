# -*- mode: python ; coding: utf-8 -*-
# PyInstaller build recipe for MP3Vault. Don't run directly: use build.ps1, which installs the
# hash-verified locks and runs the tests first.
from PyInstaller.utils.hooks import collect_data_files

# Images loaded through resourcePath() in app.py, placed at the bundle root (sys._MEIPASS)
datas = [('folder.png', '.'), ('editar.png', '.'), ('icon.ico', '.')]
# customtkinter's own theme/font files: without them the .exe crashes on launch with
# FileNotFoundError: ...customtkinter\assets\themes\blue.json
datas += collect_data_files('customtkinter')

a = Analysis(
    ['app.py'],
    pathex=[],
    binaries=[],
    datas=datas,
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='MP3Vault',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    # UPX-packed executables trigger far more antivirus false positives; size isn't worth it
    upx=False,
    runtime_tmpdir=None,
    # GUI app: no console window. Errors go to the rotating log (core.logs, "Logs" button)
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['icon.ico'],
)
