"""Standalone Windows entry point. No pip, venv, or external Python process."""
import argparse
from html.parser import HTMLParser
import json
from pathlib import Path
import sys
import threading
import traceback
import urllib.request
import webbrowser


def self_test(dashboard):
    client = dashboard.server.test_client()
    page = client.get("/")
    assert page.status_code == 200
    class Scripts(HTMLParser):
        def __init__(self):
            super().__init__()
            self.sources = []
        def handle_starttag(self, tag, attrs):
            if tag == "script":
                src = dict(attrs).get("src", "")
                if src.startswith("/"):
                    self.sources.append(src)
    scripts = Scripts()
    scripts.feed(page.get_data(as_text=True))
    resources = scripts.sources + ["/_dash-layout", "/_dash-dependencies", "/assets/style.css",
        "/_dash-component-suites/plotly/package_data/plotly.min.js",
        "/_dash-component-suites/dash/dcc/async-graph.js",
        "/_dash-component-suites/dash/dcc/async-dropdown.js"]
    for source in resources:
        response = client.get(source)
        assert response.status_code == 200, f"Missing packaged resource: {source}"
    assert dashboard.DATA.counties.loc["12086", "net_people"] == -39997
    assert dashboard.DATA.counties.loc["12086", "net_agi_usd"] == 498211000
    # Exercise dynamic Plotly graph loading, serialization and exports in the frozen app.
    from plotly.utils import PlotlyJSONEncoder
    for county in ["12086", "06075", "06085", "06081", "06001"]:
        profile = dashboard.county_profile(county)
        for index in [12, 14, 16]:
            json.dumps(profile[index].to_plotly_json(), cls=PlotlyJSONEncoder)
        for direction in ["in", "out"]:
            for metric in ["people", "returns"]:
                figure, _, _ = dashboard.update_flows(county, direction, metric, 12)
                json.dumps(figure.to_plotly_json(), cls=PlotlyJSONEncoder)
        assert dashboard.county_export_bytes(county).startswith(b"PK")
    for scale in ["log", "linear"]:
        figure, _, _, _ = dashboard.update_comparison("ALL", "all", 0, scale, "12086")
        json.dumps(figure.to_plotly_json(), cls=PlotlyJSONEncoder)
    research = dashboard.national_research("ALL", 0)
    assert "82.1%" in research[2] and "42.4%" in research[4] and "64.0%" in research[7]
    for index in [3, 5]:
        json.dumps(research[index].to_plotly_json(), cls=PlotlyJSONEncoder)
    assert client.get("/health").json["research_version"] == "national-v2"
    result = {"status": "passed", "frozen": bool(getattr(sys, "frozen", False)),
        "eligible_counties": len(dashboard.DATA.counties), "named_domestic_flows": len(dashboard.DATA.flows),
        "local_resources_checked": len(resources), "county_profiles_checked": 5,
        "research_version": "national-v2", "app_version": client.get("/health").json["app_version"], "national_research_checked": True}
    print(json.dumps(result), flush=True)
    return 0


def existing_app(url):
    try:
        with urllib.request.urlopen(url + "/health", timeout=.5) as response:
            health = json.load(response)
            return health.get("app") == "beyond-net-migration" and health.get("app_version") == "2.0.2"
    except (OSError, ValueError):
        return False


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--no-browser", action="store_true", help="Run without opening a browser (for verification)")
    parser.add_argument("--self-test", action="store_true", help="Verify the bundled app and exit")
    parser.add_argument("--port", type=int, default=8050)
    args = parser.parse_args()
    print("Beyond Net Migration | IRS 2022-2023", flush=True)
    print("Loading the included application and data...", flush=True)
    import app as dashboard
    if args.self_test:
        return self_test(dashboard)
    from werkzeug.serving import make_server
    for port in range(args.port, args.port + 10):
        url = f"http://127.0.0.1:{port}"
        if existing_app(url):
            print(f"Dashboard is already running: {url}", flush=True)
            if not args.no_browser:
                webbrowser.open(url)
            return 0
        try:
            httpd = make_server("127.0.0.1", port, dashboard.server, threaded=True)
            break
        except (OSError, SystemExit):
            continue
    else:
        raise RuntimeError("No free local port was found. Close a previous dashboard window and retry.")
    print(f"Dashboard ready: {url}", flush=True)
    print("Keep this window open. Press Ctrl+C or close it to stop the dashboard.", flush=True)
    if not args.no_browser:
        threading.Timer(.4, webbrowser.open, args=(url,)).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping dashboard.", flush=True)
    finally:
        httpd.server_close()
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception:
        report = traceback.format_exc()
        print(report, file=sys.stderr, flush=True)
        if "--self-test" not in sys.argv and "--no-browser" not in sys.argv:
            try:
                input("Could not start the dashboard. Press Enter to close.")
            except (EOFError, KeyboardInterrupt):
                pass
        raise SystemExit(1)
