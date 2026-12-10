"""Verify an already-starting hosted Dash instance using real HTTP requests."""
import json
import sys
import time
import urllib.request


def main():
    base = sys.argv[1].rstrip("/") if len(sys.argv) > 1 else "http://127.0.0.1:10000"
    for _ in range(60):
        try:
            with urllib.request.urlopen(base + "/health", timeout=2) as response:
                health = json.load(response)
            break
        except OSError:
            time.sleep(.5)
    else:
        raise RuntimeError("Dash did not become healthy in time.")
    assert health["app"] == "beyond-net-migration"
    assert health["eligible_counties"] == 3087
    assert health["research_version"] == "national-v2"
    for path in ["/", "/_dash-layout", "/assets/style.css", "/_dash-component-suites/plotly/package_data/plotly.min.js"]:
        with urllib.request.urlopen(base + path, timeout=15) as response:
            assert response.status == 200, path
    with urllib.request.urlopen(base + "/_dash-dependencies", timeout=10) as response:
        dependencies = json.load(response)
    key = next(item["output"] for item in dependencies if "county-title.children" in item["output"])
    outputs = [{"id": part.rsplit(".", 1)[0], "property": part.rsplit(".", 1)[1]} for part in key.strip(".").split("...")]
    payload = {"output": key, "outputs": outputs,
        "inputs": [{"id": "county-select", "property": "value", "value": "12086"}],
        "state": [], "changedPropIds": ["county-select.value"]}
    request = urllib.request.Request(base + "/_dash-update-component", data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=30) as response:
        result = json.load(response)["response"]
    assert result["county-title"]["children"] == "Miami-Dade County, FL"
    assert result["kpi-people"]["children"] == "−39,997"
    assert result["decomposition-waterfall"]["figure"]["data"][0]["customdata"][2] == 498211000
    assert "Extreme exception" in json.dumps(result["case-context"])
    key = next(item["output"] for item in dependencies if "analysis-scope.children" in item["output"])
    outputs = [{"id": part.rsplit(".", 1)[0], "property": part.rsplit(".", 1)[1]} for part in key.strip(".").split("...")]
    payload = {"output": key, "outputs": outputs,
        "inputs": [{"id": "state-filter", "property": "value", "value": "ALL"},
                   {"id": "min-returns", "property": "value", "value": 0}],
        "state": [], "changedPropIds": ["state-filter.value"]}
    request = urllib.request.Request(base + "/_dash-update-component", data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=30) as response:
        research = json.load(response)["response"]
    assert "82.1%" in research["agreement-finding"]["children"]
    assert "42.4%" in research["imbalance-finding"]["children"]
    assert "64.0%" in research["diagnostic-finding"]["children"]
    band_data = research["imbalance-bars"]["figure"]["data"][0]["customdata"]
    assert [row[1] for row in band_data] == [314, 1074, 857, 690, 152]
    assert [row[2] for row in band_data] == [133, 296, 92, 23, 1]
    print("PASS: national-v2 health, assets, three research modules and linked county callback")


if __name__ == "__main__":
    main()
