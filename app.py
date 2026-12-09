"""Beyond Net Migration — interactive Plotly Dash course project."""
from __future__ import annotations

import argparse
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

from dash import Dash, Input, Output, State, ctx, dcc, html, no_update

import charts
from migration_data import GUIDE_URL, MigrationData, PATTERNS, SOURCE_PAGE, STATE_NAMES

DATA = MigrationData.load()
DEFAULT_COUNTY = "12086"
CASES = {
    "case-miami": ("12086", "Miami-Dade"),
    "case-sf": ("06075", "San Francisco"),
    "case-santa-clara": ("06085", "Santa Clara"),
    "case-san-mateo": ("06081", "San Mateo"),
    "case-alameda": ("06001", "Alameda"),
}
GRAPH_CONFIG = {"displayModeBar": False, "responsive": True, "scrollZoom": False}
app = Dash(__name__, title="Beyond Net Migration", update_title="Updating county…",
           assets_folder=str(Path(__file__).resolve().parent / "assets"))
server = app.server


def graph(component_id, figure=None):
    heights = {"national-scatter": 445, "flow-sankey": 420, "income-comparison": 235,
               "decomposition-waterfall": 390, "connection-bars": 390}
    return dcc.Graph(id=component_id, figure=figure or charts.empty("Loading data…"), config=GRAPH_CONFIG,
                     className="plot", responsive=True, style={"height": f"{heights[component_id]}px", "width": "100%"})


def control(label, component, class_name=""):
    return html.Div([html.Label(label), component], className=f"control {class_name}")


def kpi(label, value_id, detail_id, accent=""):
    return html.Div([html.P(label, className="kpi-label"), html.Div(id=value_id, className=f"kpi-value {accent}"), html.P(id=detail_id, className="kpi-detail")], className="kpi")


def panel_heading(title, subtitle, extra=None):
    return html.Div([html.Div([html.H3(title), html.P(subtitle, className="panel-subtitle")]), extra], className="panel-heading")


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
                html.P("The national percentage weights each eligible county equally. The 545 opposite-sign counties include both directions of disagreement. A zero on either axis is reported separately."),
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


app.layout = html.Div([
    html.Header([
        html.Div([html.Span(className="brand-mark", **{"aria-hidden": "true"}), html.Span("FIELDNOTES", className="brand-name"), html.Span("/ Migration & income", className="brand-section")], className="brand"),
        html.Div([html.Span("INFO7374"), html.Span("FINAL PROJECT", className="nav-tag")], className="nav-meta"),
    ], className="topbar"),
    html.Main([
        html.Section([
            html.Div([
                html.P("IRS COUNTY-TO-COUNTY MIGRATION  /  2022–2023", className="eyebrow"),
                html.H1(["Beyond net ", html.Em("migration.")]),
                html.P("Losing people can coexist with higher incoming reported income. Explore the moves, the groups, and the arithmetic behind the gap.", className="hero-copy"),
                html.Div([html.A("National patterns", href="#national"), html.A("County flows", href="#flows"), html.A("Explain the gap", href="#decomposition")], className="section-nav"),
            ], className="hero-main"),
            html.Div([
                html.P("A DIFFERENT DIRECTION", className="insight-kicker"),
                html.Div(f"{DATA.audit['opposite_sign_share']:.1%}", className="insight-number"),
                html.P([html.Strong(f"{DATA.audit['opposite_sign_counties']:,} of {len(DATA.counties):,} counties"), " have opposite signs for net people covered and the AGI difference."], className="insight-text"),
                html.Button("Explore these counties", id="explore-opposite", n_clicks=0, className="insight-button"),
            ], className="hero-insight"),
        ], className="hero"),
        html.Section([
            control("EXPLORE A COUNTY", dcc.Dropdown(
                id="county-select", options=[{"label": r.label, "value": r.fips} for r in DATA.counties.itertuples()],
                value=DEFAULT_COUNTY, clearable=False, searchable=True, placeholder="Search a county or state…", optionHeight=38,
            ), "county-control"),
            html.Div([html.Span("Try a case", className="case-label"), html.Div([html.Button(label, id=identifier, n_clicks=0, className="case-button") for identifier, (_, label) in CASES.items()], className="case-buttons")], className="cases"),
            html.Button("Export county data", id="export-county", n_clicks=0, className="button-secondary"),
        ], className="explorer-toolbar"),
        html.Section([
            html.Div([html.Div([html.P("COUNTY PROFILE", className="eyebrow"), html.H2(id="county-title")]), html.Span(id="county-pattern", className="pattern-badge")], className="profile-heading"),
            html.Div([
                kpi("Net people covered", "kpi-people", "kpi-people-detail"),
                kpi("Inflow − outflow AGI", "kpi-agi", "kpi-agi-detail"),
                kpi("Net tax returns", "kpi-returns", "kpi-returns-detail"),
                kpi("Mean AGI gap per return", "kpi-mean", "kpi-mean-detail"),
            ], className="kpi-grid"),
            html.Div(id="county-narrative", className="county-narrative"),
        ], className="profile-section"),
        html.Section([
            html.Div([html.Div([html.P("SEE THE BIG PICTURE", className="eyebrow"), html.H2("When the two balances disagree"), html.P("Each point is one eligible county. Click a point to explore its profile.", className="section-description")]), html.Button("Download comparison CSV", id="export-comparison", n_clicks=0, className="button-secondary")], className="section-heading"),
            html.Div([
                control("State", dcc.Dropdown(id="state-filter", options=[{"label": "All states + DC", "value": "ALL"}] + [{"label": name, "value": code} for code, name in STATE_NAMES.items()], value="ALL", clearable=False)),
                control("Pattern", dcc.Dropdown(id="pattern-filter", options=[{"label": "All patterns", "value": "all"}, {"label": "Opposite signs only", "value": "opposite"}] + [{"label": meta["label"], "value": key} for key, meta in PATTERNS.items()], value="all", clearable=False)),
                control("Minimum combined returns", dcc.Dropdown(id="min-returns", options=[{"label": label, "value": value} for value, label in [(0, "No minimum"), (1000, "1,000 returns"), (10000, "10,000 returns"), (50000, "50,000 returns")]], value=0, clearable=False)),
                control("Axis scale", dcc.RadioItems(id="axis-scale", options=[{"label": "Signed log", "value": "log"}, {"label": "Linear", "value": "linear"}], value="log", inline=True, className="radio-group")),
            ], className="comparison-controls"),
            html.Div([
                html.Div([graph("national-scatter"), html.P(id="comparison-note", className="chart-note")], className="scatter-panel"),
                html.Aside([html.P("READ THE FOUR PATTERNS", className="aside-kicker"), html.Div(id="pattern-summary"), html.Div([html.Span(id="comparison-count", className="scope-number"), html.P("counties in this comparison", className="small-muted"), html.P("Filters change the comparison chart. Your selected county profile stays in place.", className="scope-note")], className="scope-summary")], className="pattern-aside"),
            ], className="national-grid panel"),
        ], className="dashboard-section", id="national"),
        html.Section([
            html.Div([html.Div([html.P("FOLLOW THE MOVES", className="eyebrow"), html.H2("Where do the groups come from — and go?"), html.P("Compare the selected county’s connections and the reported income of incoming and outgoing groups.", className="section-description")])], className="section-heading"),
            html.Div([
                html.Div([
                    panel_heading("Origins & destinations", "US domestic moves only. Band widths represent the selected count."),
                    html.Div([
                        dcc.RadioItems(id="flow-direction", options=[{"label": "Inflow", "value": "in"}, {"label": "Outflow", "value": "out"}], value="in", inline=True, className="segmented"),
                        dcc.RadioItems(id="flow-metric", options=[{"label": "People covered", "value": "people"}, {"label": "Tax returns", "value": "returns"}], value="people", inline=True, className="radio-group"),
                        dcc.Dropdown(id="flow-top-n", options=[{"label": f"Top {n}", "value": n} for n in [5, 8, 12]], value=5, clearable=False, searchable=False, className="top-n"),
                    ], className="flow-controls"),
                    graph("flow-sankey"),
                    html.P(id="flow-note", className="chart-note"),
                ], className="panel flow-panel"),
                html.Div([
                    panel_heading("Compare the income structure", "Average reported AGI for each matched tax return."),
                    graph("income-comparison"),
                    html.Div(id="income-detail", className="income-detail"),
                    html.P("These are means for different groups. The files do not reveal individual income distributions.", className="chart-note"),
                ], className="panel income-panel"),
            ], className="two-column flows-grid"),
        ], className="dashboard-section", id="flows"),
        html.Section([
            html.Div([html.Div([html.P("ACCOUNT FOR THE DIFFERENCE", className="eyebrow"), html.H2("How much comes from count, and how much from mean AGI?"), html.P("A symmetric two-factor decomposition turns the total difference into two reconciling contributions.", className="section-description")])], className="section-heading"),
            html.Div([
                html.Div([
                    panel_heading("Decompose the AGI difference", "Tax-return count contribution + mean AGI contribution = total difference."),
                    graph("decomposition-waterfall"),
                    html.Div(id="decomposition-note", className="decomposition-callout"),
                ], className="panel"),
                html.Div([
                    panel_heading("Which connections contribute?", "Largest absolute AGI differences among connections disclosed in both directions."),
                    graph("connection-bars"),
                    html.P("The remainder reconciles to the county total and includes other and undisclosed connections. A missing direction is not treated as zero.", className="chart-note"),
                ], className="panel"),
            ], className="two-column decomposition-grid"),
        ], className="dashboard-section", id="decomposition"),
        methods(),
        html.Footer([html.Div([html.Strong("Beyond Net Migration"), html.Span("A descriptive study of matched tax-return migration.")]), html.Span("Pandas · Plotly · Dash  /  IRS SOI 2022–2023")], className="footer"),
    ], className="page"),
    dcc.Download(id="county-download"), dcc.Download(id="comparison-download"),
])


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
    if row.count_component * row.mean_component < 0:
        dominant = "mean AGI" if abs(row.mean_component) > abs(row.count_component) else "tax-return count"
        smaller = "tax-return count" if dominant == "mean AGI" else "mean AGI"
        explanation = f"The {dominant} contribution outweighs the opposing {smaller} contribution, leaving an AGI difference of {charts.money(row.net_agi_usd, signed=True, digits=3)}."
    else:
        explanation = f"The two contributions together produce an AGI difference of {charts.money(row.net_agi_usd, signed=True, digits=3)}."
    details = html.Table([
        html.Thead(html.Tr([html.Th("Group"), html.Th("Tax returns"), html.Th("People / return")])),
        html.Tbody([html.Tr([html.Td(label), html.Td(charts.integer(row[f"{direction}_returns"])), html.Td(f"{row[f'{direction}_people_per_return']:.2f}")]) for direction, label in [("in", "Inflow"), ("out", "Outflow")]]),
    ])
    return (
        row.label, pattern["label"], {"color": pattern["color"], "borderColor": pattern["color"] + "40", "backgroundColor": pattern["color"] + "0e"},
        charts.integer(row.net_people, signed=True), f"{charts.integer(row.in_people)} in · {charts.integer(row.out_people)} out",
        charts.money(row.net_agi_usd, signed=True, digits=3), f"{charts.money(row.in_agi_usd)} in · {charts.money(row.out_agi_usd)} out",
        charts.integer(row.net_returns, signed=True), f"{charts.integer(row.in_returns)} in · {charts.integer(row.out_returns)} out",
        charts.money(row.mean_agi_gap, signed=True, digits=1), "Inflow mean minus outflow mean",
        story, charts.income_comparison(row), details, charts.decomposition_waterfall(row),
        explanation, charts.connection_bars(DATA, row.fips),
    )


@app.callback(
    Output("county-title", "children"), Output("county-pattern", "children"), Output("county-pattern", "style"),
    Output("kpi-people", "children"), Output("kpi-people-detail", "children"),
    Output("kpi-agi", "children"), Output("kpi-agi-detail", "children"),
    Output("kpi-returns", "children"), Output("kpi-returns-detail", "children"),
    Output("kpi-mean", "children"), Output("kpi-mean-detail", "children"),
    Output("county-narrative", "children"), Output("income-comparison", "figure"), Output("income-detail", "children"),
    Output("decomposition-waterfall", "figure"), Output("decomposition-note", "children"), Output("connection-bars", "figure"),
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


@app.callback(Output("pattern-filter", "value"), Input("explore-opposite", "n_clicks"), prevent_initial_call=True)
def explore_opposite(_):
    return "opposite"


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
    return {"app": "beyond-net-migration", "status": "ok", "eligible_counties": len(DATA.counties), "named_domestic_flows": len(DATA.flows)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8050)
    parser.add_argument("--host", default="127.0.0.1")
    args = parser.parse_args()
    app.run(host=args.host, port=args.port, debug=False)
