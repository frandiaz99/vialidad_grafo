# PyInstaller: genera dist/Racional.exe (un solo archivo, sin consola)
#   .venv\Scripts\pyinstaller racional.spec --noconfirm

a = Analysis(
    ["racional/desktop.py"],
    pathex=["."],
    datas=[("racional/web/templates", "racional/web/templates"), ("racional/web/static", "racional/web/static"),
           ("racional/data", "racional/data")],
    hiddenimports=["racional.web.app", "racional.io.pdf"],
    excludes=["tkinter", "matplotlib", "pytest"],
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, a.binaries, a.datas, [],
    name="Racional",
    console=False,
    upx=False,
)
