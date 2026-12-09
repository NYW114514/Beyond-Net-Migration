import base64
from io import BytesIO
import json
from zipfile import ZipFile

import pytest

from app import app, county_export_bytes, county_profile, update_comparison, update_flows


@pytest.fixture
def client():
    return app.server.test_client()


def post_callback(client, key, inputs, changed):
    metadata = app.callback_map[key]
    output = metadata["output"]
    def descriptor(o):
        return {"id": o.component_id, "property": o.component_property}
    outputs = [descriptor(o) for o in output] if isinstance(output, list) else descriptor(output)
    response = client.post("/_dash-update-component", json={
        "output": key, "outputs": outputs, "inputs": inputs, "state": [], "changedPropIds": [changed],
    })
    assert response.status_code == 200, response.get_data(as_text=True)
    return response.json["response"]


def test_dash_layout_and_local_assets(client):
    assert client.get("/").status_code == 200
    assert client.get("/_dash-layout").status_code == 200
    assert len(client.get("/_dash-dependencies").json) == 7
    assert client.get("/assets/style.css").status_code == 200
    assert client.get("/health").json["eligible_counties"] == 3087


def test_county_selection_recomputes_linked_views(client):
    key = next(k for k in app.callback_map if "county-title.children" in k)
    result = post_callback(client, key, [{"id": "county-select", "property": "value", "value": "06075"}], "county-select.value")
    assert result["county-title"]["children"] == "San Francisco County, CA"
    assert result["kpi-people"]["children"] == "−6,507"
    assert result["kpi-agi"]["children"] == "−$1.925B"
    assert result["decomposition-waterfall"]["figure"]["data"][0]["customdata"][2] == -1924693000


def test_national_point_click_selects_the_correct_county(client):
    key = "county-select.value"
    inputs = [{"id": "national-scatter", "property": "clickData", "value": {"points": [{"customdata": ["06085", "Santa Clara County, CA"]}]}}]
    inputs += [{"id": identifier, "property": "n_clicks", "value": 0} for identifier in ["case-miami", "case-sf", "case-santa-clara", "case-san-mateo", "case-alameda"]]
    result = post_callback(client, key, inputs, "national-scatter.clickData")
    assert result["county-select"]["value"] == "06085"


def test_empty_filter_has_clear_state():
    figure, cards, count, note = update_comparison("01", "zero_balance", 50000000, "linear", "12086")
    assert count == "0"
    assert "No counties match" in figure.layout.annotations[0].text
    assert "outside" in note


def test_direction_and_unit_controls_change_flow_totals():
    for direction, metric, total in [("in", "people", 65368), ("out", "people", 105365), ("in", "returns", 42843), ("out", "returns", 64022)]:
        figure, note, style = update_flows("12086", direction, metric, 5)
        assert sum(figure.data[0].link.value) == total
        assert f"{total:,}" in note
        assert style["height"] == "420px"


def test_more_connections_receive_more_plot_height():
    _, _, style = update_flows("12086", "in", "people", 12)
    assert style["height"] == "548px"


def test_export_contains_original_counts_and_explicit_units():
    with ZipFile(BytesIO(county_export_bytes("12086"))) as archive:
        assert set(archive.namelist()) == {"county_summary.csv", "named_inflows.csv", "named_outflows.csv", "metadata.json"}
        metadata = json.loads(archive.read("metadata.json"))
        assert metadata["fips"] == "12086"
        assert "USD" in metadata["agi_usd"]
        assert "498211000" in archive.read("county_summary.csv").decode()
