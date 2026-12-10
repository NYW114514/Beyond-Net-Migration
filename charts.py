"""Plotly views with original-value hover details and reconciling totals."""
from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from migration_data import MigrationData, PATTERNS
from research_metrics import DIAGNOSTICS, diagnostic_summary, imbalance_summary

INK = "#182b43"
MUTED = "#65758a"
TEAL = "#147d92"
GREEN = "#21856b"
RED = "#c05e61"
GOLD = "#b77919"
GRID = "#edf0f5"


def money(value: float, signed: bool = False, digits: int = 2) -> str:
    sign = "−" if value < 0 else "+" if signed and value > 0 else ""
    number = abs(value)
    for threshold, suffix in [(1e9, "B"), (1e6, "M"), (1e3, "k")]:
        if number >= threshold:
            return f"{sign}${number / threshold:,.{digits}f}{suffix}"
    return f"{sign}${number:,.0f}"


def integer(value: float, signed: bool = False) -> str:
    sign = "−" if value < 0 else "+" if signed and value > 0 else ""
    return f"{sign}{abs(value):,.0f}"


def base(fig: go.Figure, height: int = 390, **kwargs) -> go.Figure:
    fig.update_layout(
        template="plotly_white", height=height,
        font={"family": "Segoe UI, Arial, sans-serif", "size": 13, "color": INK},
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        margin={"l": 55, "r": 25, "t": 30, "b": 55},
        hoverlabel={"bgcolor": "white", "font_size": 13, "font_family": "Segoe UI, Arial, sans-serif"},
        **kwargs,
    )
    fig.update_xaxes(gridcolor=GRID, zerolinecolor="#c5ced9", title_font_size=13, automargin=True)
    fig.update_yaxes(gridcolor=GRID, zerolinecolor="#c5ced9", title_font_size=13, automargin=True)
    return fig


def empty(message: str, height: int = 390) -> go.Figure:
    fig = base(go.Figure(), height)
    fig.add_annotation(x=.5, y=.5, xref="paper", yref="paper", text=message, showarrow=False, font={"color": MUTED, "size": 15})
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    return fig


def signed_log(values):
    values = np.asarray(values, dtype=float)
    return np.sign(values) * np.log10(1 + np.abs(values))


def currency_ticks(values) -> dict:
    """Use finance-friendly B/M/k labels, including a leading minus before $."""
    low, high = min(0, min(values)), max(0, max(values))
    span = max(high - low, 1)
    rough = span / 4
    power = 10 ** np.floor(np.log10(rough))
    step = next(n * power for n in [1, 2, 2.5, 5, 10] if n * power >= rough)
    ticks = np.arange(np.floor(low / step), np.ceil(high / step) + 1) * step
    return {"tickmode": "array", "tickvals": ticks.tolist(), "ticktext": [money(float(v), digits=1) if v else "$0" for v in ticks]}


def national_scatter(frame: pd.DataFrame, selected: str, scale: str = "log") -> go.Figure:
    if frame.empty:
        return empty("No counties match these filters.<br>Choose another pattern or lower the return threshold.", 445)
    fig = go.Figure()
    transform = signed_log if scale == "log" else lambda x: np.asarray(x, dtype=float)
    custom_cols = ["fips", "label", "net_people", "net_agi_usd", "combined_returns"]
    for key, meta in PATTERNS.items():
        part = frame[frame.pattern == key]
        if part.empty:
            continue
        sizes = np.clip(5 + np.log10(1 + part.combined_returns.to_numpy()) * 1.3, 6, 14)
        fig.add_trace(go.Scatter(
            x=transform(part.net_people), y=transform(part.net_agi_usd), mode="markers",
            name=meta["label"], customdata=part[custom_cols].to_numpy(),
            marker={"size": sizes, "color": meta["color"], "opacity": .63, "line": {"width": .6, "color": "white"}},
            hovertemplate="<b>%{customdata[1]}</b><br>Net people covered: %{customdata[2]:+,.0f}<br>AGI difference: $%{customdata[3]:+,.0f}<br>Combined tax returns: %{customdata[4]:,.0f}<extra></extra>",
        ))
    if selected in frame.index:
        row = frame.loc[selected]
        fig.add_trace(go.Scatter(x=transform([row.net_people]), y=transform([row.net_agi_usd]),
            mode="markers", name=row.label, customdata=[row[custom_cols].to_list()],
            marker={"size": 20, "symbol": "circle-open", "color": INK, "line": {"width": 2.5}},
            hovertemplate="<b>%{customdata[1]}</b><br>Net people covered: %{customdata[2]:+,.0f}<br>AGI difference: $%{customdata[3]:+,.0f}<extra>Selected county</extra>",
            showlegend=False))
    base(fig, 445, showlegend=False, clickmode="event+select", uirevision=f"national-{scale}-{hash(tuple(frame.index))}")
    fig.add_hline(y=0, line_width=1.2, line_color="#9aa9ba")
    fig.add_vline(x=0, line_width=1.2, line_color="#9aa9ba")
    fig.update_xaxes(title_text="Net people covered by matched tax returns")
    fig.update_yaxes(title_text="Inflow − outflow AGI (USD)")
    if scale == "log":
        xt = np.array([-100000, -10000, -1000, -100, 0, 100, 1000, 10000, 100000])
        yt = np.array([-1e10, -1e9, -1e8, -1e7, -1e6, 0, 1e6, 1e7, 1e8, 1e9, 1e10])
        fig.update_xaxes(tickvals=signed_log(xt), ticktext=["−100k", "−10k", "−1k", "−100", "0", "100", "1k", "10k", "100k"])
        fig.update_yaxes(tickvals=signed_log(yt), ticktext=["−$10B", "−$1B", "−$100M", "−$10M", "−$1M", "$0", "$1M", "$10M", "$100M", "$1B", "$10B"])
    else:
        fig.update_yaxes(**currency_ticks(frame.net_agi_usd.to_list()))
        fig.update_xaxes(tickformat="~s")
    return fig


def imbalance_bars(frame: pd.DataFrame) -> go.Figure:
    if frame.empty:
        return empty("No eligible counties in this analysis scope.", 345)
    groups = imbalance_summary(frame)
    values = groups.opposite_share_all_counties_in_band.fillna(0).to_numpy() * 100
    labels = [f"{r.band}<br>n = {r.counties:,}" for r in groups.itertuples()]
    fig = go.Figure(go.Bar(
        y=labels, x=values, orientation="h", width=.58,
        marker_color=[GOLD if n else "#dfe5ed" for n in groups.counties],
        text=[f"{v:.1f}%" if n else "No counties" for v, n in zip(values, groups.counties)],
        textposition="outside", cliponaxis=False,
        customdata=groups[["band", "counties", "opposite_sign", "same_sign", "zero_balance"]].to_numpy(),
        hovertemplate="<b>Relative migration imbalance: %{customdata[0]}</b><br>Opposite signs: %{customdata[2]:,} / %{customdata[1]:,} counties (%{x:.1f}%)<br>Same signs: %{customdata[3]:,}<br>Zero balance: %{customdata[4]:,}<extra></extra>",
    ))
    base(fig, 345, showlegend=False)
    fig.update_yaxes(autorange="reversed", showgrid=False, tickfont_size=12)
    fig.update_xaxes(title_text="Opposite-sign counties within each band (%)",
                     range=[0, max(60, float(max(values)) * 1.2)], ticksuffix="%")
    fig.update_layout(margin={"l": 100, "r": 55, "t": 20, "b": 55})
    return fig


def diagnostic_bars(frame: pd.DataFrame) -> go.Figure:
    if not frame.opposite_signs.any():
        return empty("No opposite-sign counties in this analysis scope.<br>The three diagnostic groups are empty.", 295)
    groups = diagnostic_summary(frame)
    values = groups.share_of_opposite_sign_counties.to_numpy() * 100
    fig = go.Figure(go.Bar(
        y=[DIAGNOSTICS[key]["short"] for key in groups.diagnostic], x=values,
        orientation="h", width=.55,
        marker_color=[DIAGNOSTICS[key]["color"] for key in groups.diagnostic],
        text=[f"{n:,} · {v:.1f}%" for n, v in zip(groups.counties, values)],
        textposition="outside", cliponaxis=False,
        customdata=[[DIAGNOSTICS[r.diagnostic]["title"], r.counties, int(groups.counties.sum())] for r in groups.itertuples()],
        hovertemplate="<b>%{customdata[0]}</b><br>%{customdata[1]:,} / %{customdata[2]:,} opposite-sign counties<br>Share: %{x:.1f}%<extra></extra>",
    ))
    base(fig, 295, showlegend=False)
    fig.update_yaxes(autorange="reversed", showgrid=False, tickfont_size=12)
    fig.update_xaxes(title_text="Share of opposite-sign counties (%)", range=[0, 118], tickvals=[0, 25, 50, 75, 100], ticksuffix="%")
    fig.update_layout(margin={"l": 148, "r": 40, "t": 20, "b": 55})
    return fig


def flow_sankey(data: MigrationData, fips: str, direction: str, metric: str, top_n: int) -> go.Figure:
    row = data.counties.loc[fips]
    top = data.top_flows(fips, direction, metric, top_n)
    if top.empty or top.value.sum() <= 0:
        return empty("No disclosed flows for this county.", 405)
    is_in = direction == "in"
    center = len(top) if is_in else 0
    labels = top.label.tolist() + [row.county_name] if is_in else [row.county_name] + top.label.tolist()
    meta_labels = top.label.tolist() + [row.label] if is_in else [row.label] + top.label.tolist()
    colors = ["#b9dce3" if code else "#dfe5ed" for code in top.fips]
    node_colors = colors + [TEAL] if is_in else [TEAL] + colors
    source = list(range(len(top))) if is_in else [center] * len(top)
    target = [center] * len(top) if is_in else list(range(1, len(top) + 1))
    total = float(top.value.sum())
    links = [[label, float(value), float(value) / total * 100] for label, value in zip(top.label, top.value)]
    fig = go.Figure(go.Sankey(
        arrangement="snap", valueformat=",.0f", valuesuffix=" people" if metric == "people" else " returns",
        node={"pad": 22, "thickness": 13, "line": {"width": 0}, "label": labels,
              "color": node_colors, "customdata": meta_labels,
              "hovertemplate": "%{customdata}<br>%{value:,.0f}<extra></extra>"},
        link={"source": source, "target": target, "value": top.value.tolist(),
              "color": ["rgba(20,125,146,.22)" if code else "rgba(160,173,190,.20)" for code in top.fips],
              "customdata": links, "hovertemplate": "%{customdata[0]}<br>%{customdata[1]:,.0f} ( %{customdata[2]:.1f}% of total )<extra></extra>"},
    ))
    base(fig, max(405, int(top_n) * 39 + 80))
    fig.update_layout(margin={"l": 14, "r": 14, "t": 20, "b": 20}, font_size=12)
    return fig


def income_comparison(row: pd.Series) -> go.Figure:
    values = [row.in_mean_agi, row.out_mean_agi]
    fig = go.Figure(go.Bar(y=["Inflow", "Outflow"], x=values, orientation="h",
        marker_color=[TEAL, "#8c9caf"], width=.48,
        text=[money(v, digits=1) for v in values], textposition="outside", cliponaxis=False,
        hovertemplate="%{y}<br>Mean AGI per tax return: $%{x:,.0f}<extra></extra>"))
    base(fig, 235)
    fig.update_layout(margin={"l": 68, "r": 65, "t": 15, "b": 48})
    fig.update_xaxes(title_text="Mean AGI per tax return (USD)", **currency_ticks(values), range=[min(0, min(values) * 1.3), max(0, max(values) * 1.3) or 1])
    fig.update_yaxes(autorange="reversed", showgrid=False)
    return fig


def decomposition_waterfall(row: pd.Series) -> go.Figure:
    values = [row.count_component, row.mean_component, row.net_agi_usd]
    units = 1e9 if max(abs(v) for v in values) >= 1e9 else 1e6 if max(abs(v) for v in values) >= 1e6 else 1e3
    unit_name = {1e9: "USD billions", 1e6: "USD millions", 1e3: "USD thousands"}[units]
    fig = go.Figure(go.Waterfall(
        x=["Tax-return<br>count contribution", "Mean AGI<br>contribution", "Total AGI<br>difference"],
        measure=["relative", "relative", "total"], y=[values[0] / units, values[1] / units, 0],
        customdata=values, text=[money(v, signed=True, digits=3) for v in values],
        textposition="outside", textfont={"size": 15}, cliponaxis=False,
        connector={"line": {"color": "#9ca9b9", "width": 1.2, "dash": "dot"}},
        increasing={"marker": {"color": GREEN}}, decreasing={"marker": {"color": RED}},
        totals={"marker": {"color": TEAL}},
        hovertemplate="%{x}<br>$%{customdata:+,.0f}<extra></extra>",
    ))
    base(fig, 390, waterfallgap=.35, showlegend=False)
    # Include both the final value and both cumulative steps; outside labels need padding.
    steps = [0, values[0] / units, values[2] / units]
    low, high = min(steps), max(steps)
    span = max(high - low, 1e-6)
    fig.update_yaxes(title_text=unit_name, range=[low - span * .22, high + span * .25], zerolinewidth=1.3)
    fig.update_xaxes(showgrid=False)
    fig.update_layout(margin={"l": 65, "r": 30, "t": 35, "b": 70})
    return fig


def connection_bars(data: MigrationData, fips: str) -> go.Figure:
    part = data.connection_contributions(fips)
    labels = [label.replace(" County, ", ", ").replace(", ", "<br>").replace("Other / not separately shown", "Other / not<br>separately shown") for label in part.label]
    values = part.difference.to_list()
    fig = go.Figure(go.Bar(y=labels, x=values, orientation="h",
        marker_color=["#a9b5c4" if label.startswith("Other /") else GREEN if value >= 0 else RED for label, value in zip(part.label, values)],
        customdata=part.label,
        hovertemplate="%{customdata}<br>Inflow − outflow AGI: $%{x:+,.0f}<extra></extra>",
        text=[money(v, signed=True, digits=1) for v in values], textposition="outside", cliponaxis=False,
    ))
    base(fig, 390)
    fig.update_yaxes(autorange="reversed", showgrid=False, tickfont_size=11)
    fig.update_xaxes(title_text="AGI difference by connection (USD)", **currency_ticks(values))
    low, high = min(0, min(values)), max(0, max(values))
    width = max(high - low, 1)
    fig.update_xaxes(range=[low - .27 * width, high + .3 * width])
    fig.update_layout(margin={"l": 140, "r": 30, "t": 20, "b": 55})
    return fig
