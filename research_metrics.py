"""County-level agreement, relative people balances and exception diagnostics."""
from __future__ import annotations

import numpy as np
import pandas as pd

BAND_EDGES = [0, .01, .05, .10, .20, float("inf")]
BAND_LABELS = ["<1%", "1–<5%", "5–<10%", "10–<20%", "≥20%"]
DIAGNOSTICS = {
    "people_and_returns_agree_but_agi_opposes": {
        "short": "A · Mean AGI", "color": "#b77919",
        "title": "Mean AGI outweighs return count",
        "description": "People and return-count balances agree, but the mean AGI contribution outweighs the opposing return-count contribution.",
    },
    "people_and_returns_oppose_agi_agrees_with_returns": {
        "short": "B · People vs returns", "color": "#b85574",
        "title": "People and return counts point in different directions",
        "description": "People and return-count balances oppose each other; the AGI balance agrees with the return-count balance. People per return also matters.",
    },
    "equal_return_counts": {
        "short": "C · Equal returns", "color": "#7d8b9c",
        "title": "Equal inflow and outflow return counts",
        "description": "The return-count contribution is zero. The AGI difference comes from the difference in mean AGI per return.",
    },
}


def annotate_counties(frame: pd.DataFrame) -> pd.DataFrame:
    result = frame.copy()
    gross_people = result.in_people + result.out_people
    if (gross_people <= 0).any():
        raise ValueError("Relative people balances require a positive gross count.")
    result["people_imbalance"] = result.net_people.abs() / gross_people
    result["people_imbalance_band"] = pd.cut(
        result.people_imbalance, BAND_EDGES, labels=BAND_LABELS,
        include_lowest=True, right=False,
    )
    people_sign, returns_sign = np.sign(result.net_people), np.sign(result.net_returns)
    result["diagnostic"] = np.select([
        result.opposite_signs & (returns_sign == people_sign),
        result.opposite_signs & (returns_sign == -people_sign),
        result.opposite_signs & (returns_sign == 0),
        result.pattern == "zero_balance",
    ], [*DIAGNOSTICS, "zero_balance"], default="same_direction")
    return result


def imbalance_summary(frame: pd.DataFrame) -> pd.DataFrame:
    frame = frame if "people_imbalance_band" in frame else annotate_counties(frame)
    rows = []
    for label in BAND_LABELS:
        group = frame[frame.people_imbalance_band == label]
        n, opposite = len(group), int(group.opposite_signs.sum())
        zero = int((group.pattern == "zero_balance").sum())
        rows.append({
            "band": label, "counties": n, "same_sign": n - opposite - zero,
            "opposite_sign": opposite, "zero_balance": zero,
            "opposite_share_all_counties_in_band": opposite / n if n else None,
        })
    return pd.DataFrame(rows)


def diagnostic_summary(frame: pd.DataFrame) -> pd.DataFrame:
    frame = frame if "diagnostic" in frame else annotate_counties(frame)
    opposite = frame[frame.opposite_signs]
    counts = opposite.diagnostic.value_counts()
    return pd.DataFrame([{
        "diagnostic": key, "counties": int(counts.get(key, 0)),
        "share_of_opposite_sign_counties": int(counts.get(key, 0)) / len(opposite) if len(opposite) else 0,
    } for key in DIAGNOSTICS])


def agreement_summary(frame: pd.DataFrame) -> dict:
    n = len(frame)
    same = int(frame.pattern.isin(["both_positive", "both_negative"]).sum())
    opposite = int(frame.opposite_signs.sum())
    zero = int((frame.pattern == "zero_balance").sum())
    return {"counties": n, "same": same, "opposite": opposite, "zero": zero,
            "same_share": same / n if n else 0,
            "opposite_share": opposite / n if n else 0,
            "zero_share": zero / n if n else 0}
