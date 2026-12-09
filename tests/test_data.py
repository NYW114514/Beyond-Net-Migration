from io import BytesIO
import json
from zipfile import ZipFile

import numpy as np
import pandas as pd
import pytest

from migration_data import MigrationData, decompose


@pytest.fixture(scope="module")
def data():
    return MigrationData.load()


def test_release_scope_and_no_mirrored_double_count(data):
    assert data.audit["source_counties"] == 3143
    assert len(data.counties) == 3087
    assert len(data.flows) == 53614
    assert data.audit["inflow_outflow_mirror_equal"] is True
    assert data.counties.opposite_signs.sum() == 545
    assert not (data.flows.origin == data.flows.destination).any()
    assert not data.flows.duplicated(["origin", "destination"]).any()


def test_miami_benchmark_and_usd_conversion(data):
    row = data.counties.loc["12086"]
    assert row.net_people == -39997
    assert row.in_returns == 42843
    assert row.out_returns == 64022
    assert row.in_agi_usd == 5479702000
    assert row.out_agi_usd == 4981491000
    assert row.net_agi_usd == 498211000
    assert row.in_mean_agi == pytest.approx(127901.92096725253)
    assert row.count_component == pytest.approx(-2178376327.206584)
    assert row.mean_component == pytest.approx(2676587327.206585)


def test_all_county_decompositions_reconcile(data):
    rows = data.counties
    np.testing.assert_allclose(rows.count_component + rows.mean_component, rows.net_agi_usd, rtol=0, atol=.001)
    # Symmetry: swapping the two groups negates each contribution.
    n = data.counties.loc["06075"]
    swapped = decompose(n.out_returns, n.in_returns, n.out_agi_usd, n.in_agi_usd)
    np.testing.assert_allclose(swapped, [-n.count_component, -n.mean_component], atol=.001)


@pytest.mark.parametrize("fips", ["12086", "06075", "06085", "06081", "06001", "01001"])
@pytest.mark.parametrize("direction", ["in", "out"])
@pytest.mark.parametrize("metric", ["people", "returns"])
def test_sankey_conserves_irs_total_with_labeled_remainder(data, fips, direction, metric):
    top = data.top_flows(fips, direction, metric, 5)
    assert top.value.sum() == data.counties.loc[fips, f"{direction}_{metric}"]
    assert (top.value > 0).all()
    assert top.iloc[-1].label == "All other / unlisted counties"


@pytest.mark.parametrize("fips", ["12086", "06075", "06085", "06081", "06001"])
def test_paired_connections_and_remainder_reconcile(data, fips):
    contributions = data.connection_contributions(fips)
    assert contributions.difference.sum() == pytest.approx(data.counties.loc[fips, "net_agi_usd"], abs=.001)


def test_bay_area_cases_keep_their_actual_pattern(data):
    for fips in ["06075", "06085", "06081", "06001"]:
        assert data.counties.loc[fips, "pattern"] == "both_negative"


def test_suppression_and_zero_are_not_confused(data):
    assert data.raw_in.n1.isna().sum() == 5818
    assert data.raw_out.agi.isna().sum() == 6098
    assert not (data.counties.in_returns == -1).any()
    assert data.audit["excluded_counties"] == 56
    with pytest.raises(ValueError):
        decompose(0, 10, 0, 100)


def test_processed_exports_preserve_fips_and_units(data, tmp_path):
    data.export_processed(tmp_path)
    saved = pd.read_csv(tmp_path / "county_summary.csv", dtype={"fips": str})
    assert "06075" in saved.fips.values
    assert saved.loc[saved.fips == "12086", "net_agi_usd"].iloc[0] == 498211000
    audit = json.loads((tmp_path / "data_audit.json").read_text(encoding="utf-8"))
    assert audit["max_decomposition_error_usd"] < .001
