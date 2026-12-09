"""Reproducible IRS SOI cleaning, county metrics, and flow reconciliation.

All dollar calculations use dollars, not the raw files' thousands of dollars.
The population is matched tax returns, not every resident of a county.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import hashlib
import json

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
SOURCE_PAGE = "https://www.irs.gov/statistics/soi-tax-stats-migration-data-2022-2023"
GUIDE_URL = "https://www.irs.gov/pub/irs-soi/2223inpublicmigdoc.pdf"
SOURCES = {
    "inflow": "https://www.irs.gov/pub/irs-soi/countyinflow2223.csv",
    "outflow": "https://www.irs.gov/pub/irs-soi/countyoutflow2223.csv",
}
STATE_NAMES = {
    "01": "Alabama", "02": "Alaska", "04": "Arizona", "05": "Arkansas",
    "06": "California", "08": "Colorado", "09": "Connecticut", "10": "Delaware",
    "11": "District of Columbia", "12": "Florida", "13": "Georgia", "15": "Hawaii",
    "16": "Idaho", "17": "Illinois", "18": "Indiana", "19": "Iowa", "20": "Kansas",
    "21": "Kentucky", "22": "Louisiana", "23": "Maine", "24": "Maryland",
    "25": "Massachusetts", "26": "Michigan", "27": "Minnesota", "28": "Mississippi",
    "29": "Missouri", "30": "Montana", "31": "Nebraska", "32": "Nevada",
    "33": "New Hampshire", "34": "New Jersey", "35": "New Mexico", "36": "New York",
    "37": "North Carolina", "38": "North Dakota", "39": "Ohio", "40": "Oklahoma",
    "41": "Oregon", "42": "Pennsylvania", "44": "Rhode Island", "45": "South Carolina",
    "46": "South Dakota", "47": "Tennessee", "48": "Texas", "49": "Utah",
    "50": "Vermont", "51": "Virginia", "53": "Washington", "54": "West Virginia",
    "55": "Wisconsin", "56": "Wyoming",
}
PATTERNS = {
    "both_positive": {"label": "More people · Higher AGI", "color": "#147d92", "short": "Both positive"},
    "people_out_agi_in": {"label": "Fewer people · Higher AGI", "color": "#b77919", "short": "People down, AGI up"},
    "people_in_agi_out": {"label": "More people · Lower AGI", "color": "#b85574", "short": "People up, AGI down"},
    "both_negative": {"label": "Fewer people · Lower AGI", "color": "#7d8b9c", "short": "Both negative"},
    "zero_balance": {"label": "A zero balance", "color": "#a3a9b3", "short": "Zero balance"},
}


def decompose(n_in: float, n_out: float, agi_in: float, agi_out: float) -> tuple[float, float]:
    """Exact symmetric two-factor decomposition; N is returns and AGI is dollars."""
    if n_in <= 0 or n_out <= 0:
        raise ValueError("Both return counts must be positive to calculate mean AGI.")
    mean_in, mean_out = agi_in / n_in, agi_out / n_out
    return ((n_in - n_out) * (mean_in + mean_out) / 2,
            (mean_in - mean_out) * (n_in + n_out) / 2)


def _read(path: Path) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(f"Missing IRS source: {path}. Run python prepare_data.py --download")
    frame = pd.read_csv(path, encoding="cp1252", dtype=str)
    for col in ["y1_statefips", "y2_statefips"]:
        frame[col] = frame[col].str.zfill(2)
    for col in ["y1_countyfips", "y2_countyfips"]:
        frame[col] = frame[col].str.zfill(3)
    frame["origin"] = frame.y1_statefips + frame.y1_countyfips
    frame["destination"] = frame.y2_statefips + frame.y2_countyfips
    for col in ["n1", "n2", "agi"]:
        frame[col] = pd.to_numeric(frame[col], errors="raise").replace(-1, np.nan)
    return frame


def _domestic_edges(frame: pd.DataFrame) -> pd.DataFrame:
    # Special codes 57–59 / 96–98 are aggregate, foreign or undisclosed records.
    return frame[
        frame.y1_statefips.isin(STATE_NAMES) & frame.y2_statefips.isin(STATE_NAMES)
        & (frame.y1_countyfips != "000") & (frame.y2_countyfips != "000")
        & (frame.origin != frame.destination)
    ].copy()


def _pattern(people: float, agi: float) -> str:
    if people == 0 or agi == 0:
        return "zero_balance"
    if people > 0:
        return "both_positive" if agi > 0 else "people_in_agi_out"
    return "people_out_agi_in" if agi > 0 else "both_negative"


@dataclass
class MigrationData:
    counties: pd.DataFrame
    all_counties: pd.DataFrame
    flows: pd.DataFrame
    raw_in: pd.DataFrame
    raw_out: pd.DataFrame
    audit: dict

    @classmethod
    def load(cls, raw_dir: Path | None = None) -> "MigrationData":
        raw_dir = raw_dir or ROOT / "data" / "raw"
        incoming = _read(raw_dir / "countyinflow2223.csv")
        outgoing = _read(raw_dir / "countyoutflow2223.csv")
        metadata = outgoing[outgoing.origin == outgoing.destination].copy()
        if metadata.origin.duplicated().any():
            raise ValueError("Duplicate county identity records.")
        metadata = pd.DataFrame({
            "fips": metadata.origin, "county_name": metadata.y2_countyname.str.removesuffix(" Non-migrants"),
            "state_abbr": metadata.y2_state, "state_fips": metadata.y1_statefips,
        })
        metadata["state_name"] = metadata.state_fips.map(STATE_NAMES)
        metadata["label"] = metadata.county_name + ", " + metadata.state_abbr
        inc = incoming[(incoming.y1_statefips == "97") & (incoming.y1_countyfips == "000")]
        out = outgoing[(outgoing.y2_statefips == "97") & (outgoing.y2_countyfips == "000")]
        inc = inc[["destination", "n1", "n2", "agi"]].rename(columns={"destination": "fips", "n1": "in_returns", "n2": "in_people", "agi": "in_agi_k"})
        out = out[["origin", "n1", "n2", "agi"]].rename(columns={"origin": "fips", "n1": "out_returns", "n2": "out_people", "agi": "out_agi_k"})
        all_counties = metadata.merge(inc, on="fips", how="left", validate="one_to_one").merge(out, on="fips", how="left", validate="one_to_one")
        required = ["in_returns", "out_returns", "in_people", "out_people", "in_agi_k", "out_agi_k"]
        valid = all_counties[required].notna().all(axis=1) & (all_counties.in_returns > 0) & (all_counties.out_returns > 0) & (all_counties.in_people >= 0) & (all_counties.out_people >= 0)
        counties = all_counties.loc[valid].copy()
        for direction in ["in", "out"]:
            counties[f"{direction}_agi_usd"] = counties[f"{direction}_agi_k"] * 1000
            counties[f"{direction}_mean_agi"] = counties[f"{direction}_agi_usd"] / counties[f"{direction}_returns"]
            counties[f"{direction}_people_per_return"] = counties[f"{direction}_people"] / counties[f"{direction}_returns"]
        counties["net_people"] = counties.in_people - counties.out_people
        counties["net_returns"] = counties.in_returns - counties.out_returns
        counties["net_agi_usd"] = counties.in_agi_usd - counties.out_agi_usd
        counties["combined_returns"] = counties.in_returns + counties.out_returns
        counties["mean_agi_gap"] = counties.in_mean_agi - counties.out_mean_agi
        counties["count_component"] = counties.net_returns * (counties.in_mean_agi + counties.out_mean_agi) / 2
        counties["mean_component"] = counties.mean_agi_gap * counties.combined_returns / 2
        counties["pattern"] = [_pattern(p, a) for p, a in zip(counties.net_people, counties.net_agi_usd)]
        counties["opposite_signs"] = counties.pattern.isin(["people_out_agi_in", "people_in_agi_out"])
        counties = counties.sort_values("label").set_index("fips", drop=False)
        flows = _domestic_edges(incoming)
        mirror = _domestic_edges(outgoing)
        if flows.duplicated(["origin", "destination"]).any():
            raise ValueError("Duplicate named flow: this would double-count migration.")
        check = flows.merge(mirror, on=["origin", "destination"], how="outer", suffixes=("_in", "_out"), indicator=True, validate="one_to_one")
        mirror_equal = bool((check._merge == "both").all() and all(np.allclose(check[f"{c}_in"], check[f"{c}_out"], equal_nan=True) for c in ["n1", "n2", "agi"]))
        labels = metadata.set_index("fips").label.to_dict()
        flows["origin_label"] = flows.origin.map(labels)
        flows["destination_label"] = flows.destination.map(labels)
        flows["agi_usd"] = flows.agi * 1000
        residuals = {}
        for direction, key in [("in", "destination"), ("out", "origin")]:
            sums = flows.groupby(key)[["n1", "n2"]].sum()
            aligned = sums.reindex(counties.index, fill_value=0)
            for metric, source in [("returns", "n1"), ("people", "n2")]:
                remainder = counties[f"{direction}_{metric}"] - aligned[source]
                if (remainder < -1e-6).any():
                    raise ValueError(f"Named {direction} {metric} flows exceed their IRS county totals.")
                residuals[f"{direction}_{metric}_min_remainder"] = float(remainder.min())
        error = counties.count_component + counties.mean_component - counties.net_agi_usd
        if error.abs().max() > 0.001:
            raise ValueError("Decomposition does not reconcile to the AGI difference.")
        audit = {
            "release": "2022–2023", "scope": "US domestic county-to-county migration; matched tax returns",
            "raw_inflow_rows": len(incoming), "raw_outflow_rows": len(outgoing),
            "source_counties": len(all_counties), "eligible_counties": len(counties),
            "excluded_counties": int((~valid).sum()), "named_domestic_flows": len(flows),
            "opposite_sign_counties": int(counties.opposite_signs.sum()),
            "opposite_sign_share": float(counties.opposite_signs.mean()),
            "inflow_outflow_mirror_equal": mirror_equal,
            "max_decomposition_error_usd": float(error.abs().max()),
            "suppressed_raw_inflow_cells": {c: int(incoming[c].isna().sum()) for c in ["n1", "n2", "agi"]},
            "suppressed_raw_outflow_cells": {c: int(outgoing[c].isna().sum()) for c in ["n1", "n2", "agi"]},
            "sources": {name: {"url": url, "sha256": hashlib.sha256((raw_dir / url.rsplit("/", 1)[1]).read_bytes()).hexdigest()} for name, url in SOURCES.items()},
            **residuals,
        }
        return cls(counties, all_counties, flows, incoming, outgoing, audit)

    def comparison(self, state: str = "ALL", pattern: str = "all", min_returns: int = 0) -> pd.DataFrame:
        frame = self.counties
        if state != "ALL":
            frame = frame[frame.state_fips == state]
        if pattern == "opposite":
            frame = frame[frame.opposite_signs]
        elif pattern in PATTERNS:
            frame = frame[frame.pattern == pattern]
        return frame[frame.combined_returns >= int(min_returns or 0)].copy()

    def county_flows(self, fips: str, direction: str) -> pd.DataFrame:
        if direction not in {"in", "out"}:
            raise ValueError("Direction must be 'in' or 'out'.")
        key = "destination" if direction == "in" else "origin"
        counterpart = "origin" if direction == "in" else "destination"
        result = self.flows[self.flows[key] == fips].copy()
        result["counterpart"] = result[counterpart]
        result["counterpart_label"] = result[f"{counterpart}_label"]
        return result

    def top_flows(self, fips: str, direction: str, metric: str = "people", top_n: int = 6) -> pd.DataFrame:
        col = {"people": "n2", "returns": "n1"}[metric]
        flows = self.county_flows(fips, direction).dropna(subset=[col]).nlargest(top_n, col)
        result = pd.DataFrame({"label": flows.counterpart_label, "value": flows[col], "fips": flows.counterpart})
        total = float(self.counties.loc[fips, f"{direction}_{metric}"])
        remainder = total - result.value.sum()
        if remainder > 0:
            result = pd.concat([result, pd.DataFrame([{"label": "All other / unlisted counties", "value": remainder, "fips": ""}])], ignore_index=True)
        return result.reset_index(drop=True)

    def connection_contributions(self, fips: str, limit: int = 6) -> pd.DataFrame:
        # An absent / undisclosed counterpart is not assumed to be a zero flow.
        incoming = self.county_flows(fips, "in")[["counterpart", "counterpart_label", "agi_usd"]]
        outgoing = self.county_flows(fips, "out")[["counterpart", "agi_usd"]]
        pairs = incoming.merge(outgoing, on="counterpart", how="inner", suffixes=("_in", "_out"), validate="one_to_one").dropna(subset=["agi_usd_in", "agi_usd_out"])
        pairs["difference"] = pairs.agi_usd_in - pairs.agi_usd_out
        top = pairs.loc[pairs.difference.abs().nlargest(limit).index].copy()
        result = top[["counterpart_label", "difference"]].rename(columns={"counterpart_label": "label"})
        remainder = float(self.counties.loc[fips, "net_agi_usd"]) - result.difference.sum()
        result = pd.concat([result, pd.DataFrame([{"label": "Other / not separately shown", "difference": remainder}])], ignore_index=True)
        return result

    def export_processed(self, output_dir: Path | None = None) -> None:
        output_dir = output_dir or ROOT / "data" / "processed"
        output_dir.mkdir(exist_ok=True, parents=True)
        self.counties.to_csv(output_dir / "county_summary.csv", index=False)
        self.flows[["origin", "destination", "origin_label", "destination_label", "n1", "n2", "agi_usd"]].to_csv(output_dir / "domestic_flows.csv", index=False)
        (output_dir / "data_audit.json").write_text(json.dumps(self.audit, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    dataset = MigrationData.load()
    dataset.export_processed()
    print(json.dumps(dataset.audit, indent=2, ensure_ascii=True))
