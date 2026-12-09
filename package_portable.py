"""Package the completed PyInstaller folder and report actual artifact sizes."""
from pathlib import Path
import hashlib
import json
import shutil
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parent
FOLDER = ROOT / "dist" / "Beyond-Net-Migration-Windows"

if __name__ == "__main__":
    assert (FOLDER / "Beyond Net Migration.exe").is_file(), "Build portable.spec first."
    shutil.copy2(ROOT / "portable_instructions.txt", FOLDER / "READ ME FIRST.txt")
    files = sorted(path for path in FOLDER.rglob("*") if path.is_file())
    archive_path = ROOT / "dist" / "Beyond-Net-Migration-Windows-x64.zip"
    with ZipFile(archive_path, "w", ZIP_DEFLATED, compresslevel=9) as archive:
        for path in files:
            archive.write(path, path.relative_to(FOLDER.parent))
    with ZipFile(archive_path) as archive:
        assert archive.testzip() is None
    result = {
        "platform": "Windows x64", "format": "PyInstaller one-folder portable app",
        "archive": archive_path.name, "compressed_bytes": archive_path.stat().st_size,
        "uncompressed_bytes": sum(path.stat().st_size for path in files),
        "exe_bytes": (FOLDER / "Beyond Net Migration.exe").stat().st_size,
        "files": len(files), "sha256": hashlib.sha256(archive_path.read_bytes()).hexdigest(),
    }
    (ROOT / "dist" / "portable_package_info.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))
