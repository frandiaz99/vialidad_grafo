# PyInstaller: genera dist/TormentaDiseno.exe (un solo archivo, sin consola)
#   .venv\Scripts\pyinstaller tormenta.spec --noconfirm

a = Analysis(
    ["tormenta/desktop.py"],
    pathex=["."],
    datas=[("tormenta/web/templates", "tormenta/web/templates"), ("tormenta/web/static", "tormenta/web/static")],
    hiddenimports=["tormenta.web.app"],
    excludes=["tkinter", "matplotlib", "pytest", "numpy"],
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, a.binaries, a.datas, [],
    name="TormentaDiseno",
    console=False,
    upx=False,
)
