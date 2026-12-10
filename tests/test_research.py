"""Evidence checks for the research claims and their filter denominators."""
import numpy as np
import pytest

from app import CASES, DATA, app, national_research
from research_audit import analyze
from research_metrics import agreement_summary, diagnostic_summary, imbalance_summary
from tests.test_app import post_callback


def test_national_claims_are_reproduced_from_source_data():
    summary, _, bands, exceptions = analyze(DATA)
    assert (summary["same_sign"], summary["opposite_sign"], summary["zero_balance"]) == (2534, 545, 8)
    assert summary["denominator"] == 3087
    assert bands.counties.tolist() == [314, 1074, 857, 690, 152]
    assert bands.opposite_sign.tolist() == [133, 296, 92, 23, 1]
    assert bands.zero_balance.tolist() == [8, 0, 0, 0, 0]
    assert summary["opposite_counties_with_imbalance_below_5_percent"] == 429
    assert summary["opposite_counties_with_imbalance_at_least_20_percent"][0]["fips"] == "12086"
    assert exceptions.diagnostic.value_counts().tolist() == [349, 188, 8]


def test_relative_balance_uses_gross_migrant_people_not_returns():
    miami = DATA.counties.loc["12086"]
    assert miami.people_imbalance == pytest.approx(39997 / (65368 + 105365))
    assert str(miami.people_imbalance_band) == "≥20%"
    # Counties with an exactly zero people balance remain in their band but not
    # in either direction category, or in the opposite-county diagnostic sample.
    zeros = DATA.counties[DATA.counties.net_people == 0]
    assert len(zeros) == 8
    assert agreement_summary(zeros)["zero"] == 8
    assert diagnostic_summary(zeros).counties.sum() == 0
    assert imbalance_summary(zeros).iloc[0].zero_balance == 8


def test_diagnostic_groups_keep_people_and_return_units_distinct():
    opposite = DATA.counties[DATA.counties.opposite_signs]
    groups = diagnostic_summary(opposite)
    assert groups.counties.tolist() == [349, 188, 8]
    a = opposite[opposite.diagnostic == groups.iloc[0].diagnostic]
    b = opposite[opposite.diagnostic == groups.iloc[1].diagnostic]
    c = opposite[opposite.diagnostic == groups.iloc[2].diagnostic]
    assert (np.sign(a.net_people) == np.sign(a.net_returns)).all()
    assert (a.mean_component.abs() > a.count_component.abs()).all()
    assert (np.sign(b.net_people) == -np.sign(b.net_returns)).all()
    assert (np.sign(b.net_agi_usd) == np.sign(b.net_returns)).all()
    assert (c.count_component == 0).all()


def test_state_filter_changes_all_research_denominators_via_http():
    key = next(key for key in app.callback_map if "analysis-scope.children" in key)
    result = post_callback(app.server.test_client(), key, [
        {"id": "state-filter", "property": "value", "value": "12"},
        {"id": "min-returns", "property": "value", "value": 1000},
    ], "state-filter.value")
    florida = DATA.comparison("12", "all", 1000)
    n = len(florida)
    opposite = int(florida.opposite_signs.sum())
    assert f"{n:,} eligible counties" in result["analysis-scope"]["children"]
    assert f"{opposite:,} opposite-sign counties" in result["diagnostic-scope"]["children"]
    band_data = result["imbalance-bars"]["figure"]["data"][0]["customdata"]
    assert sum(row[1] for row in band_data) == n
    assert sum(row[2] for row in band_data) == opposite
    dependencies = app.callback_map[key]["inputs"]
    assert {item["id"] for item in dependencies} == {"state-filter", "min-returns"}


def test_empty_scope_and_no_exception_scope_do_not_infer_percentages():
    empty = national_research("01", 50000000)
    assert "no eligible counties" in empty[2]
    assert "No opposite-sign counties" in empty[7]
    # A single-county analysis can validly have zero opposite-sign counties.
    dc = national_research("11", 0)
    if not DATA.comparison("11", "all", 0).opposite_signs.any():
        assert "No opposite-sign counties" in dc[7]
        assert "No opposite-sign counties" in dc[5].layout.annotations[0].text


def test_volume_filter_does_not_assume_the_national_monotonic_order():
    filtered = national_research("ALL", 50000)
    assert "66 eligible counties" in filtered[0]
    assert "Read the intermediate bands" in filtered[4]
    assert "more common near" not in filtered[4]
    bands = imbalance_summary(DATA.comparison("ALL", "all", 50000))
    assert bands.iloc[-1].counties == 3
    assert bands.iloc[-1].opposite_sign == 1


def test_layout_order_and_four_case_selection_rule():
    client = app.server.test_client()
    layout = client.get("/_dash-layout").json
    ids = []
    def walk(node):
        if isinstance(node, dict):
            if node.get("props", {}).get("id"):
                ids.append(node["props"]["id"])
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)
    walk(layout)
    assert len(ids) == len(set(ids)), "Dash IDs must be unique"
    assert [ids.index(key) for key in ["data", "national", "boundary", "structure", "county-case", "conclusions"]] == sorted(
        ids.index(key) for key in ["data", "national", "boundary", "structure", "county-case", "conclusions"])
    for identifier in ["case-maricopa", "case-los-angeles", "case-broward", "case-tarrant"]:
        row = DATA.counties.loc[CASES[identifier][0]]
        assert row.combined_returns == DATA.counties[DATA.counties.pattern == row.pattern].combined_returns.max()
    assert client.get("/health").json["research_version"] == "national-v2"
