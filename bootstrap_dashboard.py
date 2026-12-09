"""Set up this extracted project's own Python environment before launching Dash."""
from pathlib import Path
import argparse
import json
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
VENV_PYTHON = ROOT / ".venv" / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
PROBE = "import json,importlib.metadata as m; import dash,pandas,plotly; print(json.dumps({k:m.version(k) for k in ['dash','pandas','plotly']}))"


def expected_versions():
    return dict(line.strip().split("==", 1) for line in (ROOT / "requirements.txt").read_text(encoding="utf-8-sig").splitlines() if line.strip() and not line.lstrip().startswith("#"))


def dependencies_ready(python, expected):
    if not python.is_file():
        return False
    try:
        result = subprocess.run([str(python), "-c", PROBE], capture_output=True, text=True, timeout=45)
        return result.returncode == 0 and json.loads(result.stdout) == expected
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return False


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--setup-only", action="store_true", help="Install/check dependencies without opening the dashboard")
    args = parser.parse_args()
    if sys.version_info < (3, 10):
        print("Python 3.10 or newer is required. This project was tested with Python 3.13.", flush=True)
        return 1
    try:
        if not VENV_PYTHON.is_file():
            print("First run: creating a local Python environment in this folder...", flush=True)
            subprocess.run([sys.executable, "-m", "venv", str(ROOT / ".venv")], check=True, cwd=ROOT)
        expected = expected_versions()
        if not dependencies_ready(VENV_PYTHON, expected):
            print("Installing dashboard dependencies. Internet access is required for this first setup.", flush=True)
            subprocess.run([str(VENV_PYTHON), "-m", "pip", "install", "--disable-pip-version-check", "-r", str(ROOT / "requirements.txt")], check=True, cwd=ROOT)
            if not dependencies_ready(VENV_PYTHON, expected):
                print("Dependencies could not be loaded. See the installation output above.", flush=True)
                return 1
        print("Dashboard environment is ready.", flush=True)
        if args.setup_only:
            return 0
        return subprocess.call([str(VENV_PYTHON), str(ROOT / "run_dashboard.py")], cwd=ROOT)
    except subprocess.CalledProcessError:
        print("Setup did not finish. Check your internet connection and rerun Start Dashboard.cmd. See README.md for manual setup.", flush=True)
        return 1
    except OSError as error:
        print(f"Could not start the environment: {error}", flush=True)
        return 1
    except KeyboardInterrupt:
        print("\nStartup stopped.", flush=True)
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
