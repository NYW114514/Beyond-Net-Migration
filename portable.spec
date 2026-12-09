# Build with: .venv\Scripts\python.exe -m PyInstaller --noconfirm portable.spec
from pathlib import Path
import os
import sys
from PyInstaller.utils.hooks import collect_data_files, copy_metadata

root = Path(SPECPATH)
# A venv created from Anaconda needs its base DLL search directory during analysis.
# Only the actually used DLLs are bundled, not the entire Anaconda environment.
conda_bin = Path(sys.base_prefix) / "Library" / "bin"
binaries = []
if conda_bin.is_dir():
    os.environ["PATH"] = str(conda_bin) + os.pathsep + os.environ.get("PATH", "")
    binaries = [(str(conda_bin / name), ".") for name in
                ["ffi.dll", "LIBBZ2.dll", "libmpdec-4.dll", "libssl-3-x64.dll", "libcrypto-3-x64.dll", "sqlite3.dll"]
                if (conda_bin / name).is_file()]
datas = [(str(root / "assets"), "assets"),
         (str(root / "data" / "raw" / "countyinflow2223.csv"), "data/raw"),
         (str(root / "data" / "raw" / "countyoutflow2223.csv"), "data/raw")]
for package in ["dash", "plotly", "narwhals"]:
    datas += collect_data_files(package)
for distribution in ["dash", "plotly", "pandas", "numpy", "Flask", "Werkzeug", "narwhals"]:
    datas += copy_metadata(distribution)

a = Analysis([str(root / "portable_dashboard.py")], pathex=[str(root)], binaries=binaries, datas=datas,
    hiddenimports=[], hookspath=[], hooksconfig={}, runtime_hooks=[],
    excludes=["pytest", "_pytest", "IPython", "jupyter", "notebook", "matplotlib", "scipy", "tkinter", "PyQt5", "PyQt6", "PySide6", "pandas.tests", "numpy.tests"],
    noarchive=False, optimize=1)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="Beyond Net Migration",
    debug=False, bootloader_ignore_signals=False, strip=False, upx=False, console=True)
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name="Beyond-Net-Migration-Windows")
