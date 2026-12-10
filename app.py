"""Beyond Net Migration — interactive Plotly Dash course project."""
from __future__ import annotations

import argparse
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

from dash import Dash, Input, Output, State, ctx, dcc, html, no_update

import charts
from dashboard_layout import build_layout
from migration_data import GUIDE_URL, MigrationData, PATTERNS, SOURCE_PAGE, STATE_NAMES
from research_metrics import DIAGNOSTICS, agreement_summary, annotate_counties, diagnostic_summary, imbalance_summary

DATA = MigrationData.load()
DATA.counties = annotate_counties(DATA.counties)
DEFAULT_COUNTY = "12086"
CASES = {
    "case-maricopa": ("04013", "Maricopa"),
    "case-los-angeles": ("06037", "Los Angeles"),
    "case-broward": ("12011", "Broward"),
    "case-tarrant": ("48439", "Tarrant"),
    "case-miami": ("12086", "Miami-Dade"),
    "case-santa-clara": ("06085", "Santa Clara"),
}
GRAPH_CONFIG = {"displayModeBar": False, "responsive": True, "scrollZoom": False}
app = Dash(__name__, title="Beyond Net Migration", update_title="Updating county…",
           assets_folder=str(Path(__file__).resolve().parent / "assets"))
server = app.server


def graph(component_id, figure=None):
    heights = {"national-scatter": 445, "flow-sankey": 420, "income-comparison": 235,
               "decomposition-waterfall": 390, "connection-bars": 390,
               "imbalance-bars": 345, "diagnostic-bars": 295}
    return dcc.Graph(id=component_id, figure=figure or charts.empty("Loading data…"), config=GRAPH_CONFIG,
                     className="plot", responsive=True, style={"height": f"{heights[component_id]}px", "width": "100%"})


def methods():
    return html.Details([
        html.Summary(["Definitions, data quality & the decomposition", html.Span("Read methodology", className="details-hint")]),
        html.Div([
            html.Div([
                html.H4("What the records represent"),
                html.P("IRS links individual income tax returns filed in 2022 and 2023 using year-to-year mailing addresses. The analysis covers domestic moves between US counties, including county equivalents and DC."),
                html.P("N1 counts tax returns. N2 counts the individuals covered by those returns. Neither is a complete census of residents. AGI is taken from the second matched return, generally reflecting income earned in tax year 2022; it can include income earned before the move."),
                html.P("A positive AGI difference means the incoming group's reported AGI exceeds the outgoing group's reported AGI. It measures a group comparison, rather than dollars transferred between places or a causal income gain."),
            ]),
            html.Div([
                html.H4("A consistent comparison"),
                html.P(f"{DATA.audit['source_counties']:,} county entries appear in the source files. The national comparison uses {len(DATA.counties):,} counties with disclosed domestic inflow and outflow counts and AGI, and positive return counts. {DATA.audit['excluded_counties']} entries are excluded."),
                html.P("National percentages weight each eligible county equally and are rounded independently. The 545 opposite-sign counties include both directions of disagreement. A zero on either axis is reported separately. The 8 zero-people-balance counties are distinct from the 8 opposite-sign counties with equal return counts in diagnostic group C."),
                html.P("IRS suppression code −1 is treated as unavailable. Named county flows exclude foreign moves, non-movers and subtotal records. The mirrored inflow and outflow files are not added together. Unlisted flows stay in a labeled remainder."),
            ]),
            html.Div([
                html.H4("Why the two contributions add up"),
                html.P("Total AGI = tax returns × mean AGI per return. The symmetric decomposition averages the two possible replacement orders."),
                html.Div("Count contribution = (Nᵢ − Nₒ) × (μᵢ + μₒ) / 2", className="equation"),
                html.Div("Mean contribution = (μᵢ − μₒ) × (Nᵢ + Nₒ) / 2", className="equation"),
                html.P("These two terms sum to inflow AGI minus outflow AGI. Counts use tax returns, rather than people. This is a descriptive accounting decomposition. Means can be sensitive to a small number of high-income returns; the files do not disclose the individual income distribution."),
            ]),
        ], className="methods-grid"),
        html.Div([
            html.A("IRS release & downloads", href=SOURCE_PAGE, target="_blank", rel="noopener noreferrer"),
            html.A("IRS definitions & record layouts", href=GUIDE_URL, target="_blank", rel="noopener noreferrer"),
            html.A("Decomposition reference", href="https://www.census.gov/library/publications/1993/demo/p23-186.html", target="_blank", rel="noopener noreferrer"),
            html.Span("Raw release files and SHA-256 checksums are included with the project."),
        ], className="source-links"),
    ], className="methodology", id="methodology")


app.layout = build_layout(DATA, CASES, graph, methods, DEFAULT_COUNTY)


def county_profile(fips):
    row = DATA.counties.loc[fips if fips in DATA.counties.index else DEFAULT_COUNTY]
    pattern = PATTERNS[row.pattern]
    people_direction = "more" if row.net_people > 0 else "fewer" if row.net_people < 0 else "the same number of"
    agi_direction = "higher" if row.net_agi_usd > 0 else "lower" if row.net_agi_usd < 0 else "equal"
    people_sentence = (f"{row.county_name} recorded {charts.integer(abs(row.net_people))} {people_direction} people covered in inflow than outflow. "
                       if row.net_people else f"{row.county_name} recorded equal numbers of people covered in inflow and outflow. ")
    agi_sentence = (f"The incoming group's reported AGI was {charts.money(abs(row.net_agi_usd))} {agi_direction} than the outgoing group's."
                    if row.net_agi_usd else "The two groups reported equal AGI totals.")
    story = [html.Strong(people_sentence), agi_sentence]
    if row.opposite_signs:
        group = DIAGNOSTICS[row.diagnostic]
        case_context = [html.Strong(f"RQ3 group {group['short'][0]} · {group['title']}. "), group["description"]]
    elif row.pattern == "zero_balance":
        case_context = [html.Strong("Zero-balance county. "), "This county is counted separately from both same-sign and opposite-sign counties."]
    else:
        case_context = [html.Strong("Same-direction county. "), "This case illustrates the national majority pattern and is outside the three opposite-sign diagnostic groups."]
    if row.fips == "12086":
        tail = DATA.counties[DATA.counties.people_imbalance >= .20]
        case_context = [html.Strong("Extreme exception · Miami-Dade. "),
            f"Its relative migration imbalance is {row.people_imbalance:.1%}. It is the only opposite-sign county among the {len(tail):,} counties with an imbalance of at least 20% in the full national sample. Mean AGI per incoming return is {row.in_mean_agi / row.out_mean_agi - 1:.1%} higher than mean AGI per outgoing return. ", *case_context]
    if row.fips != "12086":
        case_context += [f" Relative migration imbalance: {row.people_imbalance:.1%}."]
    if row.count_component * row.mean_component < 0:
        dominant = "mean AGI" if abs(row.mean_component) > abs(row.count_component) else "tax-return count"
        smaller = "tax-return count" if dominant == "mean AGI" else "mean AGI"
        explanation = f"The {dominant} contribution outweighs the opposing {smaller} contribution, leaving an AGI difference of {charts.money(row.net_agi_usd, signed=True, digits=3)}."
    else:
        explanation = f"The two contributions together produce an AGI difference of {charts.money(row.net_agi_usd, signed=True, digits=3)}."
    details = html.Table([
        html.Thead(html.Tr([html.Th("Group"), html.Th("People"), html.Th("Tax returns"), html.Th("People / return")])),
        html.Tbody([html.Tr([html.Td(label), html.Td(charts.integer(row[f"{direction}_people"])), html.Td(charts.integer(row[f"{direction}_returns"])), html.Td(f"{row[f'{direction}_people_per_return']:.2f}")]) for direction, label in [("in", "Inflow"), ("out", "Outflow")]]),
    ])
    return (
        row.label, pattern["label"], {"color": pattern["color"], "borderColor": pattern["color"] + "40", "backgroundColor": pattern["color"] + "0e"},
        charts.integer(row.net_people, signed=True), f"{charts.integer(row.in_people)} in · {charts.integer(row.out_people)} out",
        charts.money(row.net_agi_usd, signed=True, digits=3), f"{charts.money(row.in_agi_usd)} in · {charts.money(row.out_agi_usd)} out",
        charts.integer(row.net_returns, signed=True), f"{charts.integer(row.in_returns)} in · {charts.integer(row.out_returns)} out",
        charts.money(row.mean_agi_gap, signed=True, digits=1), "Inflow mean minus outflow mean",
        story, charts.income_comparison(row), details, charts.decomposition_waterfall(row),
        explanation, charts.connection_bars(DATA, row.fips), case_context,
    )


@app.callback(
    Output("county-title", "children"), Output("county-pattern", "children"), Output("county-pattern", "style"),
    Output("kpi-people", "children"), Output("kpi-people-detail", "children"),
    Output("kpi-agi", "children"), Output("kpi-agi-detail", "children"),
    Output("kpi-returns", "children"), Output("kpi-returns-detail", "children"),
    Output("kpi-mean", "children"), Output("kpi-mean-detail", "children"),
    Output("county-narrative", "children"), Output("income-comparison", "figure"), Output("income-detail", "children"),
    Output("decomposition-waterfall", "figure"), Output("decomposition-note", "children"), Output("connection-bars", "figure"),
    Output("case-context", "children"),
    Input("county-select", "value"),
)
def update_county(fips):
    return county_profile(fips)


@app.callback(Output("county-select", "value"), Input("national-scatter", "clickData"),
              *[Input(identifier, "n_clicks") for identifier in CASES], prevent_initial_call=True)
def select_county(click_data, *_):
    if ctx.triggered_id in CASES:
        return CASES[ctx.triggered_id][0]
    if ctx.triggered_id == "national-scatter" and click_data:
        value = click_data.get("points", [{}])[0].get("customdata", [None])[0]
        return value if value in DATA.counties.index else no_update
    return no_update


@app.callback(Output("pattern-filter", "value"), Output("state-filter", "value"),
              Output("min-returns", "value"), Output("axis-scale", "value"),
              Input("explore-opposite", "n_clicks"), Input("reset-analysis", "n_clicks"), prevent_initial_call=True)
def change_national_view(*_):
    if ctx.triggered_id == "reset-analysis":
        return "all", "ALL", 0, "log"
    return "opposite", no_update, no_update, no_update


def national_research(state, minimum):
    # Never condition RQ2 or RQ3 on the outcome selected in the scatter-only filter.
    frame = DATA.comparison(state, "all", minimum)
    stats = agreement_summary(frame)
    n = stats["counties"]
    scope = f"Analysis scope: {STATE_NAMES.get(state, 'All states + DC')} · {n:,} eligible counties · minimum {minimum or 0:,} combined returns. Applies to RQ1–RQ3; county selection is independent."
    cards = [html.Div([html.P(label, className="kpi-label"),
        html.Div(f"{stats[key + '_share']:.1%}" if n else "—", className="kpi-value"),
        html.P(f"{stats[key]:,} / {n:,} counties" if n else "No eligible counties", className="kpi-detail")], className="kpi")
        for label, key in [("Same direction · current scope", "same"), ("Opposite directions · current scope", "opposite"), ("Zero balance · current scope", "zero")]]
    if n:
        agreement = f"Finding · {stats['same_share']:.1%} ({stats['same']:,}/{n:,}) have the same direction; {stats['opposite_share']:.1%} ({stats['opposite']:,}/{n:,}) have opposite directions. {stats['zero']:,} zero balances remain separate."
    else:
        agreement = "No finding in this scope: no eligible counties meet the state and return-volume filters."
    bands = imbalance_summary(frame)
    occupied = bands[bands.counties > 0]
    if len(occupied) >= 2:
        first, last = occupied.iloc[0], occupied.iloc[-1]
        rates = f"{first.opposite_share_all_counties_in_band:.1%} ({int(first.opposite_sign):,}/{int(first.counties):,}) in the {first.band} band versus {last.opposite_share_all_counties_in_band:.1%} ({int(last.opposite_sign):,}/{int(last.counties):,}) in the {last.band} band."
        if state == "ALL" and not minimum:
            boundary = "Finding · Divergence is more common near a balanced people flow: " + rates
        else:
            boundary = "Finding in this scope · Opposite-sign rates are " + rates + " Read the intermediate bands and their sample sizes alongside these endpoints."
    elif len(occupied) == 1:
        row = occupied.iloc[0]
        boundary = f"Only the {row.band} band contains counties in this scope: {int(row.opposite_sign):,}/{int(row.counties):,} have opposite signs ({row.opposite_share_all_counties_in_band:.1%}). There is no between-band comparison."
    else:
        boundary = "No finding in this scope: no eligible counties are available for the relative-balance comparison."
    groups = diagnostic_summary(frame)
    total = stats["opposite"]
    diagnostic_scope = f"Denominator: {total:,} opposite-sign counties within the {n:,}-county analysis scope. Percentages refer to exceptions, not all counties or people."
    if total:
        a, b, c = groups.counties.tolist()
        diagnostic = f"Finding · Among {total:,} opposite-sign counties, {a:,} ({a / total:.1%}) are in group A, {b:,} ({b / total:.1%}) in group B, and {c:,} ({c / total:.1%}) in group C. People/return-count differences and mean AGI contributions describe distinct structures."
    else:
        diagnostic = "No opposite-sign counties in this scope. The three exception groups contain zero counties; no diagnostic shares are inferred."
    return scope, cards, agreement, charts.imbalance_bars(frame), boundary, charts.diagnostic_bars(frame), diagnostic_scope, diagnostic


@app.callback(Output("analysis-scope", "children"), Output("agreement-metrics", "children"),
              Output("agreement-finding", "children"), Output("imbalance-bars", "figure"),
              Output("imbalance-finding", "children"), Output("diagnostic-bars", "figure"),
              Output("diagnostic-scope", "children"), Output("diagnostic-finding", "children"),
              Input("state-filter", "value"), Input("min-returns", "value"))
def update_national_research(state, minimum):
    return national_research(state, minimum)


@app.callback(Output("national-scatter", "figure"), Output("pattern-summary", "children"),
              Output("comparison-count", "children"), Output("comparison-note", "children"),
              Input("state-filter", "value"), Input("pattern-filter", "value"), Input("min-returns", "value"),
              Input("axis-scale", "value"), Input("county-select", "value"))
def update_comparison(state, pattern, minimum, scale, fips):
    frame = DATA.comparison(state, pattern, minimum)
    counts = frame.pattern.value_counts()
    cards = [html.Div([
        html.Div([html.Span(meta["short"], className="pattern-name", style={"color": meta["color"]}), html.Strong(f"{counts.get(key, 0):,}")], className="pattern-row-heading"),
        html.Div(html.Div(style={"width": f"{counts.get(key, 0) / max(len(frame), 1) * 100}%", "backgroundColor": meta["color"]}), className="pattern-track"),
    ], className="pattern-row") for key, meta in PATTERNS.items() if key != "zero_balance" or counts.get(key, 0)]
    scale_note = "Signed-log axes preserve signs and spread out small values; hover shows original values." if scale == "log" else "Linear axes show the original balances; hover for exact values."
    selection_note = " Selected county is outside these comparison filters." if fips not in frame.index else " The outlined point is the selected county."
    note = f"{scale_note} Point size reflects combined inflow and outflow tax returns.{selection_note}"
    return charts.national_scatter(frame, fips, scale), cards, f"{len(frame):,}", note


@app.callback(Output("flow-sankey", "figure"), Output("flow-note", "children"), Output("flow-sankey", "style"),
              Input("county-select", "value"), Input("flow-direction", "value"), Input("flow-metric", "value"), Input("flow-top-n", "value"))
def update_flows(fips, direction, metric, top_n):
    fips = fips if fips in DATA.counties.index else DEFAULT_COUNTY
    top = DATA.top_flows(fips, direction, metric, int(top_n))
    named_sum = top.loc[top.fips != "", "value"].sum()
    total = top.value.sum()
    share = named_sum / total if total else 0
    unit = "people covered" if metric == "people" else "tax returns"
    verb = "entering" if direction == "in" else "leaving"
    note = f"{charts.integer(total)} {unit} {verb} this county. The named top {top_n} account for {share:.1%}; the remainder includes other published and unlisted domestic connections."
    height = max(420, int(top_n) * 39 + 80)
    return charts.flow_sankey(DATA, fips, direction, metric, int(top_n)), note, {"height": f"{height}px", "width": "100%"}


def county_export_bytes(fips: str) -> bytes:
    row = DATA.counties.loc[fips]
    buffer = BytesIO()
    with ZipFile(buffer, "w", ZIP_DEFLATED) as archive:
        archive.writestr("county_summary.csv", DATA.counties.loc[[fips]].to_csv(index=False))
        for direction in ["in", "out"]:
            archive.writestr(f"named_{direction}flows.csv", DATA.county_flows(fips, direction)[["origin", "destination", "origin_label", "destination_label", "n1", "n2", "agi_usd"]].to_csv(index=False))
        archive.writestr("metadata.json", json.dumps({"county": row.label, "fips": fips, "release": "2022–2023", "scope": DATA.audit["scope"], "n1": "tax returns", "n2": "individuals covered by matched returns", "agi_usd": "AGI from second matched return, in USD", "remainder": "County totals include domestic flows not individually disclosed; named flow CSVs alone do not sum to totals.", "source": SOURCE_PAGE, "definitions": GUIDE_URL, "decomposition": "Symmetric two-factor accounting decomposition; contributions use return counts, not N2."}, indent=2))
    return buffer.getvalue()


@app.callback(Output("county-download", "data"), Input("export-county", "n_clicks"), State("county-select", "value"), prevent_initial_call=True)
def export_county(_, fips):
    return dcc.send_bytes(county_export_bytes(fips), f"migration_{fips}_2022-2023.zip")


@app.callback(Output("comparison-download", "data"), Input("export-comparison", "n_clicks"),
              State("state-filter", "value"), State("pattern-filter", "value"), State("min-returns", "value"), prevent_initial_call=True)
def export_comparison(_, state, pattern, minimum):
    frame = DATA.comparison(state, pattern, minimum)
    return dcc.send_data_frame(frame.to_csv, "county_comparison_2022-2023.csv", index=False)


@server.get("/health")
def health():
    return {"app": "beyond-net-migration", "status": "ok", "eligible_counties": len(DATA.counties), "named_domestic_flows": len(DATA.flows), "research_version": "national-v2", "app_version": "2.0.1"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8050)
    parser.add_argument("--host", default="127.0.0.1")
    args = parser.parse_args()
    app.run(host=args.host, port=args.port, debug=False)
