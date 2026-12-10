"""Build a clean handoff ZIP with source, tests, documentation and IRS data."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parent

if __name__ == "__main__":
    files = [ROOT / name for name in [
        "app.py", "dashboard_layout.py", "charts.py", "migration_data.py", "research_metrics.py", "research_audit.py", "prepare_data.py", "run_dashboard.py", "bootstrap_dashboard.py",
        "package_project.py", "requirements.txt", "requirements-dev.txt", "requirements-lock.txt",
        "portable_dashboard.py", "portable.spec", "package_portable.py", "verify_portable.py", "portable_instructions.txt", "requirements-build.txt",
        "requirements-web.txt", "gunicorn.conf.py", "render.yaml", ".python-version", "smoke_web.py", ".github/workflows/check.yml",
        "README.md", "RESEARCH_PLAN.txt", "PRESENTATION_SCRIPT.txt", "Start Dashboard.cmd", "dashboard-preview.jpg", ".gitignore", ".gitattributes",
    ]]
    for folder in ["assets", "tests", "data"]:
        files.extend(p for p in (ROOT / folder).rglob("*") if p.is_file() and p.suffix in {".py", ".csv", ".json", ".css"})
    destination = ROOT / "dist" / "Beyond-Net-Migration.zip"
    destination.parent.mkdir(exist_ok=True)
    with ZipFile(destination, "w", ZIP_DEFLATED) as archive:
        for path in files:
            archive.write(path, Path("Beyond-Net-Migration") / path.relative_to(ROOT))
    with ZipFile(destination) as archive:
        assert archive.testzip() is None
        assert not any(".venv/" in name or "__pycache__" in name or "research_screening" in name for name in archive.namelist())
        print(f"Packaged {len(archive.namelist())} files: {destination} ({destination.stat().st_size:,} bytes)")
