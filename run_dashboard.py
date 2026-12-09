"""Open the browser after the local Dash app is ready, and manage its process."""
from pathlib import Path
import json
import subprocess
import sys
import time
import urllib.request
import webbrowser

URL = "http://127.0.0.1:8050"


def is_ready():
    try:
        with urllib.request.urlopen(f"{URL}/health", timeout=.8) as response:
            return json.load(response).get("app") == "beyond-net-migration"
    except (OSError, ValueError):
        return False


def main():
    if is_ready():
        webbrowser.open(URL)
        print(f"Dashboard is already running at {URL}")
        return
    process = subprocess.Popen([sys.executable, "app.py"], cwd=Path(__file__).resolve().parent)
    try:
        for _ in range(90):
            if process.poll() is not None:
                raise SystemExit("Dashboard stopped before it was ready. Check the message above; port 8050 may already be in use.")
            if is_ready():
                webbrowser.open(URL)
                print(f"Opened {URL}. Keep this console open; press Ctrl+C to stop.")
                process.wait()
                return
            time.sleep(.3)
        raise SystemExit("Dashboard did not become ready in time. See README.md for manual startup.")
    except KeyboardInterrupt:
        print("\nStopping the dashboard.")
    finally:
        if process.poll() is None:
            process.terminate()
            process.wait(timeout=10)


if __name__ == "__main__":
    main()
