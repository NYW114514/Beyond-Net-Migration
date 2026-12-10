"""Reproduce the national research findings from the bundled IRS release.

This is a descriptive, single-release county comparison. Rates weight counties
equally, and the imbalance bands are fixed absolute cutoffs, not quantiles.
Running this module writes reviewable evidence, without changing the dashboard.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from migration_data import MigrationData
from research_metrics import annotate_counties, imbalance_summary


def analyze(data: MigrationData) -> tuple[dict, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    frame = annotate_counties(data.counties)
    if frame.people_imbalance_band.isna().any():
        raise ValueError("Unclassified people imbalance.")
    patterns = frame.pattern.value_counts().rename_axis("pattern").reset_index(name="counties")
    patterns["share_all_eligible_counties"] = patterns.counties / len(frame)
    bands = imbalance_summary(frame)
    exceptions = frame[frame.opposite_signs].copy()
    people_sign = np.sign(exceptions.net_people)
    returns_sign = np.sign(exceptions.net_returns)
    conditions = [returns_sign == people_sign, returns_sign == -people_sign, returns_sign == 0]
    exceptions["diagnostic"] = np.select(conditions, [
        "people_and_returns_agree_but_agi_opposes",
        "people_and_returns_oppose_agi_agrees_with_returns",
        "equal_return_counts",
    ], default="unclassified")
    if (exceptions.diagnostic == "unclassified").any():
        raise ValueError("Unclassified exception.")
    agi_sign = np.sign(exceptions.net_agi_usd)
    if not (agi_sign == -people_sign).all():
        raise ValueError("Exception does not have opposite people and AGI signs.")
    first = exceptions[conditions[0]]
    if not ((first.in_mean_agi + first.out_mean_agi > 0).all()
            and (first.mean_component.abs() > first.count_component.abs()).all()):
        raise ValueError("Mean-contribution claim is not supported for every county in group 1.")
    second = exceptions[conditions[1]]
    if not (np.sign(second.net_agi_usd) == np.sign(second.net_returns)).all():
        raise ValueError("Group 2 AGI does not agree with return-count direction.")
    if not np.allclose(frame.count_component + frame.mean_component, frame.net_agi_usd, atol=.001, rtol=0):
        raise ValueError("Decompositions do not reconcile.")
    diagnostics = exceptions.diagnostic.value_counts().rename_axis("diagnostic").reset_index(name="counties")
    diagnostics["share_of_opposite_sign_counties"] = diagnostics.counties / len(exceptions)
    sensitivity = []
    for minimum in [0, 1000, 10000, 50000]:
        selected = frame[frame.combined_returns >= minimum]
        sensitivity.append({
            "minimum_combined_returns": minimum, "counties": len(selected),
            "opposite_sign_counties": int(selected.opposite_signs.sum()),
            "opposite_share": float(selected.opposite_signs.mean()),
            "imbalance_bands": imbalance_summary(selected).to_dict("records"),
        })
    same = int(frame.pattern.isin(["both_positive", "both_negative"]).sum())
    zero = int((frame.pattern == "zero_balance").sum())
    assert same + len(exceptions) + zero == len(frame)
    assert int(bands.counties.sum()) == len(frame)
    assert int(diagnostics.counties.sum()) == len(exceptions)
    large_imbalance_exceptions = exceptions[exceptions.people_imbalance >= .20]
    summary = {
        "release": "2022–2023", "unit_of_analysis": "county",
        "population": "eligible domestic matched-tax-return county summaries",
        "weighting": "one equal weight per eligible county; not population weighted",
        "denominator": len(frame), "same_sign": same, "opposite_sign": len(exceptions),
        "zero_balance": zero, "same_sign_share": same / len(frame),
        "opposite_sign_share": len(exceptions) / len(frame),
        "same_sign_share_excluding_zero_balances": same / (len(frame) - zero),
        "patterns": patterns.to_dict("records"),
        "people_imbalance_definition": "abs(in_people-out_people)/(in_people+out_people)",
        "people_imbalance_bands": bands.to_dict("records"),
        "opposite_counties_with_imbalance_below_5_percent": int((exceptions.people_imbalance < .05).sum()),
        "exception_diagnostics": diagnostics.to_dict("records"),
        "sensitivity_by_minimum_return_volume": sensitivity,
        "opposite_counties_with_imbalance_at_least_20_percent": large_imbalance_exceptions[
            ["fips", "label", "people_imbalance", "net_people", "net_agi_usd"]
        ].to_dict("records"),
        "interpretation_limits": [
            "Descriptive association in one release, not a causal or out-of-sample predictive result.",
            "The imbalance denominator is gross people covered in domestic moves, not resident population.",
            "Zero balances remain a separate category in every band; shares use all counties in each band.",
            "The two-factor decomposition uses tax returns, not people; the diagnostics separate the units.",
            "Small filtered groups must display their denominators; monotonicity is not guaranteed after filtering.",
            "AGI compares reported group income; it is not an actual money transfer or measured local welfare gain.",
            "Miami-Dade is an extreme exception, not a representative national county or a representative exception.",
        ],
    }
    return summary, patterns, bands, exceptions


def main() -> None:
    data = MigrationData.load()
    summary, patterns, bands, exceptions = analyze(data)
    output = Path(__file__).resolve().parent / "data" / "processed"
    output.mkdir(parents=True, exist_ok=True)
    (output / "research_summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8",
    )
    patterns.to_csv(output / "national_pattern_summary.csv", index=False)
    bands.to_csv(output / "people_imbalance_summary.csv", index=False)
    exceptions[["fips", "label", "pattern", "people_imbalance", "net_people", "net_returns",
                "net_agi_usd", "count_component", "mean_component", "diagnostic"]].to_csv(
                    output / "opposite_sign_diagnostics.csv", index=False)
    print(json.dumps({key: summary[key] for key in [
        "denominator", "same_sign", "opposite_sign", "zero_balance", "people_imbalance_bands",
        "exception_diagnostics", "opposite_counties_with_imbalance_at_least_20_percent",
    ]}, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
