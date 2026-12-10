"""Test the shipped ZIP from a relocated directory with no Python on child PATH."""
from pathlib import Path
import base64
import hashlib
import json
import os
import socket
import subprocess
import tempfile
import time
import urllib.request
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent


def request_json(url, payload=None):
    body = json.dumps(payload).encode() if payload is not None else None
    request = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=10) as response:
        assert response.status == 200
        return json.load(response)


def invoke(base, dependencies, fragment, inputs, state=None):
    key = next(item["output"] for item in dependencies if fragment in item["output"])
    def output_descriptor(value):
        component, prop = value.rsplit(".", 1)
        return {"id": component, "property": prop}
    outputs = [output_descriptor(part) for part in key.strip(".").split("...")] if key.startswith("..") else output_descriptor(key)
    return request_json(base + "/_dash-update-component", {"output": key, "outputs": outputs,
        "inputs": inputs, "state": state or [], "changedPropIds": [inputs[0]["id"] + "." + inputs[0]["property"]]})["response"]


def main():
    started = time.monotonic()
    archive = ROOT / "dist" / "Beyond-Net-Migration-Windows-x64.zip"
    stage = Path(tempfile.mkdtemp(prefix="portable-relocation-", dir=ROOT / "build")).resolve()
    with ZipFile(archive) as package:
        for name in package.namelist():
            assert (stage / name).resolve().is_relative_to(stage)
        package.extractall(stage)
    executable = stage / "Beyond-Net-Migration-Windows" / "Beyond Net Migration.exe"
    env = {key: value for key, value in os.environ.items()
           if not key.upper().startswith(("PYTHON", "CONDA")) and key.upper() != "VIRTUAL_ENV"}
    windows = Path(os.environ.get("SystemRoot", "C:/Windows"))
    env["PATH"] = str(windows / "System32") + os.pathsep + str(windows)
    env["HTTP_PROXY"] = env["HTTPS_PROXY"] = "http://127.0.0.1:9"
    env["NO_PROXY"] = "127.0.0.1,localhost"
    flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
    result = subprocess.run([str(executable), "--self-test"], cwd=stage, env=env,
        capture_output=True, text=True, timeout=45, creationflags=flags)
    if result.returncode:
        raise RuntimeError(result.stdout + result.stderr)
    test = json.loads(result.stdout.strip().splitlines()[-1])
    assert test["frozen"] and test["status"] == "passed"
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    base = f"http://127.0.0.1:{port}"
    with (stage / "server.log").open("w", encoding="utf-8") as log:
        process = subprocess.Popen([str(executable), "--no-browser", "--port", str(port)],
            cwd=stage, env=env, stdout=log, stderr=subprocess.STDOUT, creationflags=flags)
        try:
            for _ in range(100):
                if process.poll() is not None:
                    raise RuntimeError("Portable server stopped: " + (stage / "server.log").read_text(encoding="utf-8"))
                try:
                    health = request_json(base + "/health")
                    break
                except OSError:
                    time.sleep(.2)
            else:
                raise RuntimeError("Portable server did not become ready.")
            assert health["eligible_counties"] == 3087
            assert health["research_version"] == "national-v2"
            assert health["app_version"] == "2.0.2"
            with urllib.request.urlopen(base, timeout=10) as response:
                assert response.status == 200
            dependencies = request_json(base + "/_dash-dependencies")
            research = invoke(base, dependencies, "analysis-scope.children", [
                {"id": "state-filter", "property": "value", "value": "ALL"},
                {"id": "min-returns", "property": "value", "value": 0}])
            assert "82.1%" in research["agreement-finding"]["children"]
            assert "42.4%" in research["imbalance-finding"]["children"]
            assert "64.0%" in research["diagnostic-finding"]["children"]
            profile = invoke(base, dependencies, "county-title.children", [
                {"id": "county-select", "property": "value", "value": "06085"}])
            assert profile["county-title"]["children"] == "Santa Clara County, CA"
            assert profile["kpi-people"]["children"] == "−20,338"
            assert profile["decomposition-waterfall"]["figure"]["data"][0]["customdata"][2] == -2807256000
            flows = invoke(base, dependencies, "flow-sankey.figure", [
                {"id": "county-select", "property": "value", "value": "12086"},
                {"id": "flow-direction", "property": "value", "value": "out"},
                {"id": "flow-metric", "property": "value", "value": "returns"},
                {"id": "flow-top-n", "property": "value", "value": 12}])
            assert "64,022 tax returns leaving" in flows["flow-note"]["children"]
            download = invoke(base, dependencies, "county-download.data", [
                {"id": "export-county", "property": "n_clicks", "value": 1}], [
                {"id": "county-select", "property": "value", "value": "12086"}])
            assert base64.b64decode(download["county-download"]["data"]["content"]).startswith(b"PK")
        finally:
            process.terminate()
            process.wait(timeout=10)
    report = {"status": "passed", "archive_sha256": hashlib.sha256(archive.read_bytes()).hexdigest(),
        "relocated_directory": str(stage), "python_and_conda_removed_from_child_path": True,
        "external_http_proxy_blocked_in_child": True, "frozen_self_test": test,
        "real_http_checks": ["home page", "national-v2 health", "three national research modules", "county selection callback", "flow unit/direction callback", "county ZIP download"],
        "duration_seconds": round(time.monotonic() - started, 2)}
    (ROOT / "dist" / "portable_verification.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
