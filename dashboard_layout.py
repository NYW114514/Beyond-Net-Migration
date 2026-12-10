"""National research first; selected-county interpretation second."""
from dash import dcc, html

from migration_data import GUIDE_URL, PATTERNS, SOURCE_PAGE, STATE_NAMES
from research_metrics import DIAGNOSTICS, agreement_summary, diagnostic_summary, imbalance_summary


def build_layout(data, cases, graph, methods, default_county):
    baseline = agreement_summary(data.counties)
    bands = imbalance_summary(data.counties)
    diagnostics = diagnostic_summary(data.counties)
    n = baseline["counties"]

    def heading(kicker, title, description, extra=None):
        return html.Div([html.Div([html.P(kicker, className="eyebrow"), html.H2(title),
            html.P(description, className="section-description")]), extra], className="section-heading")

    def metric(label, value, detail):
        return html.Div([html.P(label, className="kpi-label"), html.Div(value, className="kpi-value"),
                         html.P(detail, className="kpi-detail")], className="kpi")

    def county_kpi(label, identifier, detail):
        return html.Div([html.P(label, className="kpi-label"), html.Div(id=identifier, className="kpi-value"),
                         html.P(id=detail, className="kpi-detail")], className="kpi")

    def control(label, child):
        return html.Div([html.Label(label), child], className="control")

    return html.Div([
        html.Header([
            html.Div([html.Span(className="brand-mark", **{"aria-hidden": "true"}),
                html.Span("FIELDNOTES", className="brand-name"), html.Span("/ Migration & reported income", className="brand-section")], className="brand"),
            html.Div([html.Span("INFO7374"), html.Span("FINAL PROJECT", className="nav-tag")], className="nav-meta"),
        ], className="topbar"),
        html.Main([
            html.Section([
                html.Div([
                    html.P("U.S. COUNTY-TO-COUNTY MIGRATION  /  IRS 2022–2023", className="eyebrow"),
                    html.H1(["Beyond net ", html.Em("migration.")]),
                    html.P("Migration redistributes people across counties, along with the reported income associated with incoming and outgoing groups.", className="hero-copy"),
                    html.P("Across U.S. counties, how closely do net migration and incoming-minus-outgoing adjusted gross income (AGI) align? When do their directions diverge, and what statistical structures account for the difference?", className="hero-context"),
                    html.Div([html.A(label, href=href) for label, href in [
                        ("Data", "#data"), ("RQ1 · Agreement", "#national"), ("RQ2 · Boundary", "#boundary"),
                        ("RQ3 · Structure", "#structure"), ("County case", "#county-case"), ("Conclusions", "#conclusions"),
                    ]], className="section-nav"),
                ], className="hero-main"),
                html.Aside([
                    html.P("THE NATIONAL BASELINE", className="insight-kicker"),
                    html.Div(f"{baseline['same_share']:.1%}", className="insight-number"),
                    html.P([html.Strong(f"{baseline['same']:,} of {n:,} counties"), " have people and AGI balances in the same direction."], className="insight-text"),
                    html.Div([
                        html.Div([html.Strong(f"{baseline['opposite_share']:.1%}"), html.Span("opposite signs")]),
                        html.Div([html.Strong(f"{baseline['zero_share']:.1%}"), html.Span("zero balance")]),
                    ], className="baseline-secondary"),
                    html.P("Full national sample · equal county weights", className="small-muted"),
                ], className="hero-insight"),
            ], className="hero"),

            html.Section([
                heading("DATA & SCOPE", "Two county balances, one consistent comparison",
                        "The unit of analysis is the county. Both balances use domestic migration covered by matched tax returns."),
                html.Div([
                    html.Div([html.H3("People balance"), html.P("People covered by incoming returns − people covered by outgoing returns.", className="definition-text"),
                              html.P("N2 counts people covered by matched returns; it is not a census of all residents.", className="small-muted")], className="definition-card"),
                    html.Div([html.H3("AGI balance"), html.P("Incoming returns’ AGI total − outgoing returns’ AGI total.", className="definition-text"),
                              html.P("AGI (adjusted gross income) is an income amount reported on U.S. tax returns. Here we compare county-level totals associated with incoming and outgoing returns.", className="small-muted")], className="definition-card"),
                    html.Div([html.H3("National sample"), html.P(f"{n:,} eligible counties and county equivalents; each county has equal weight.", className="definition-text"),
                              html.P("2022–2023 refers to matched filing years. AGI generally reflects tax year 2022 and may precede the move.", className="small-muted")], className="definition-card"),
                ], className="definition-grid"),
                html.Details([
                    html.Summary(["Source & data preparation", html.Span("4 reproducible steps", className="details-hint")]),
                    html.Ol([
                        html.Li("Select official domestic migration subtotals for county balances; separate foreign moves and non-movers."),
                        html.Li(f"Treat IRS suppression code −1 as unavailable. Of {data.audit['source_counties']:,} source county entries, {data.audit['excluded_counties']} lack the required eligible values."),
                        html.Li("Convert AGI from thousands of dollars to dollars; preserve leading zeros in county FIPS identifiers."),
                        html.Li(f"Do not add mirrored inflow and outflow files together. Retain {len(data.flows):,} unique named domestic connections; use a labeled remainder for flows not shown individually."),
                    ], className="cleaning-steps"),
                    html.Div([html.A("IRS source & downloads", href=SOURCE_PAGE, target="_blank", rel="noopener noreferrer"),
                              html.A("IRS record definitions", href=GUIDE_URL, target="_blank", rel="noopener noreferrer")], className="source-links"),
                ], className="methodology source-methods", open=True),
            ], className="data-section", id="data"),

            html.Section([
                heading("RQ1 · NATIONAL AGREEMENT", "Do people and AGI balances point in the same direction?",
                        "Positive and negative balances form four patterns. Zero balances remain a separate category."),
                html.Div([
                    control("State · applies to RQ1–RQ3", dcc.Dropdown(id="state-filter", options=[{"label": "All states + DC", "value": "ALL"}] + [{"label": name, "value": code} for code, name in STATE_NAMES.items()], value="ALL", clearable=False)),
                    control("Minimum combined tax returns · RQ1–RQ3", dcc.Dropdown(id="min-returns", options=[{"label": label, "value": value} for value, label in [(0, "No minimum"), (1000, "1,000 returns"), (10000, "10,000 returns"), (50000, "50,000 returns")]], value=0, clearable=False)),
                    html.Button("Reset national view", id="reset-analysis", n_clicks=0, className="button-secondary"),
                ], className="analysis-controls panel"),
                html.P(id="analysis-scope", className="analysis-scope"),
                html.Div([
                    metric("Same direction · national", f"{baseline['same_share']:.1%}", f"{baseline['same']:,} counties"),
                    metric("Opposite directions · national", f"{baseline['opposite_share']:.1%}", f"{baseline['opposite']:,} counties"),
                    metric("Zero balance · national", f"{baseline['zero_share']:.1%}", f"{baseline['zero']:,} counties"),
                ], id="agreement-metrics", className="kpi-grid national-kpis"),
                html.Div([
                    control("Scatter points only", dcc.Dropdown(id="pattern-filter", options=[{"label": "All patterns", "value": "all"}, {"label": "Opposite signs only", "value": "opposite"}] + [{"label": meta["label"], "value": key} for key, meta in PATTERNS.items()], value="all", clearable=False)),
                    control("Scatter axes", dcc.RadioItems(id="axis-scale", options=[{"label": "Signed log", "value": "log"}, {"label": "Linear", "value": "linear"}], value="log", inline=True, className="radio-group")),
                    html.Button("Show opposite-sign points", id="explore-opposite", n_clicks=0, className="button-secondary"),
                    html.Button("Download plotted counties", id="export-comparison", n_clicks=0, className="button-secondary"),
                ], className="scatter-controls"),
                html.Div([
                    html.Div([graph("national-scatter"), html.P(id="comparison-note", className="chart-note")], className="scatter-panel"),
                    html.Aside([html.P("COUNTIES PLOTTED", className="aside-kicker"), html.Div(id="pattern-summary"),
                        html.Div([html.Span(id="comparison-count", className="scope-number"), html.P("points in this scatter view", className="small-muted"),
                        html.P("Point filters affect this scatter and its download only. State and return-volume filters apply to all three research modules.", className="scope-note")], className="scope-summary")], className="pattern-aside"),
                ], className="national-grid panel"),
                html.Div(id="agreement-finding", className="research-finding", role="status"),
                html.P("Click a point to update the county case below. Selecting a county does not change the national analysis scope.", className="module-note"),
            ], className="dashboard-section", id="national"),

            html.Section([
                heading("RQ2 · BOUNDARY OF AGREEMENT", "When are opposite directions more common?",
                        "Compare divergence rates across fixed bands of relative migration imbalance."),
                html.Div([
                    html.P("Relative migration imbalance measures how far incoming and outgoing people counts differ, relative to their combined total. A value near zero means the two flows are close to balance.", className="measure-intro"),
                    html.Details([
                        html.Summary("How this measure is calculated"),
                        html.Div("Relative migration imbalance = |inflow people − outflow people| / (inflow people + outflow people)", className="equation balance-equation"),
                    ], className="measure-definition"),
                    graph("imbalance-bars"),
                    html.P("Each percentage uses all counties in its band, including any zero balances. n is the band’s county count. This ratio measures migration imbalance, not resident population growth.", className="chart-note"),
                ], className="panel"),
                html.Div(id="imbalance-finding", className="research-finding", role="status"),
                html.P("A descriptive association in this release. Filtered groups can be small; their rates need not follow the national ordering.", className="module-note"),
            ], className="dashboard-section", id="boundary"),

            html.Section([
                heading("RQ3 · STRUCTURE OF THE EXCEPTIONS", "What distinguishes the opposite-sign counties?",
                        "First separate people from tax returns; then examine return-count and mean AGI contributions."),
                html.Div([
                    html.Div([
                        html.Strong("Tax returns connect the two county totals. "),
                        "People totals depend on the number of returns and the people covered per return. AGI totals depend on the number of returns and mean AGI per return. These are aggregate relationships within each county.",
                    ], className="measure-intro"),
                    graph("diagnostic-bars"),
                    html.P(id="diagnostic-scope", className="chart-note"),
                    html.Div([html.Div([html.P(meta["short"], className="diagnostic-label", style={"color": meta["color"]}),
                        html.H3(meta["title"]), html.P(meta["description"])], className="diagnostic-card") for meta in DIAGNOSTICS.values()], className="diagnostic-grid"),
                ], className="panel"),
                html.Div(id="diagnostic-finding", className="research-finding", role="status"),
            ], className="dashboard-section", id="structure"),

            html.Section([
                heading("COUNTY CASE · INTERPRETING A NATIONAL CATEGORY", "Read the aggregate structure of a selected county",
                        "County examples illustrate the national categories. Miami-Dade is retained as an extreme exception."),
                html.Div([
                    control("Explore a county", dcc.Dropdown(id="county-select", options=[{"label": r.label, "value": r.fips} for r in data.counties.itertuples()], value=default_county, clearable=False, searchable=True, optionHeight=38)),
                    html.Div([html.Span("Four patterns, an extreme case & a local comparison", className="case-label"),
                        html.Div([html.Button(label, id=identifier, n_clicks=0, className="case-button") for identifier, (_, label) in cases.items()], className="case-buttons")], className="cases"),
                    html.Button("Export county data", id="export-county", n_clicks=0, className="button-secondary"),
                ], className="explorer-toolbar"),
                html.P("The four pattern examples have the largest combined return counts in their respective quadrants; they illustrate high-volume cases, not statistical averages. County selection is independent of the national filters.", className="module-note"),
                html.Div([
                    html.Div([html.Div([html.P("COUNTY PROFILE", className="eyebrow"), html.H2(id="county-title")]), html.Span(id="county-pattern", className="pattern-badge")], className="profile-heading"),
                    html.Div([
                        county_kpi("Net people covered", "kpi-people", "kpi-people-detail"),
                        county_kpi("Inflow − outflow AGI", "kpi-agi", "kpi-agi-detail"),
                        county_kpi("Net tax returns", "kpi-returns", "kpi-returns-detail"),
                        county_kpi("Mean AGI gap per return", "kpi-mean", "kpi-mean-detail"),
                    ], className="kpi-grid"),
                    html.Div(id="county-narrative", className="county-narrative"),
                    html.Div(id="case-context", className="case-context"),
                ], className="profile-section"),
                html.Div([
                    html.Div([
                        html.Div([html.H3("Aggregate income structure"), html.P("Group averages explain county totals; they are not individual observations.", className="panel-subtitle")], className="panel-heading"),
                        graph("income-comparison"), html.Div(id="income-detail", className="income-detail"),
                        html.P("Return counts connect the people total through people covered per return, and the AGI total through mean AGI per return.", className="chart-note"),
                    ], className="panel income-panel"),
                    html.Div([
                        html.Div([html.H3("Decompose the AGI balance"), html.P("Return-count contribution + mean AGI contribution = total difference.", className="panel-subtitle")], className="panel-heading"),
                        graph("decomposition-waterfall"), html.Div(id="decomposition-note", className="decomposition-callout"),
                    ], className="panel"),
                ], className="two-column county-structure-grid", id="decomposition"),
            ], className="dashboard-section", id="county-case"),

            html.Details([
                html.Summary([html.Div([html.P("OPTIONAL DEEP DIVE", className="eyebrow"), html.H2("Which county connections sit behind the totals?")]),
                              html.Span("Open flow analysis", className="details-hint")]),
                html.P("These views follow the selected county above. They provide connection-level context and do not change the national findings.", className="section-description deep-description"),
                html.Div([
                    html.Div([
                        html.Div([html.H3("Origins & destinations"), html.P("Domestic moves; widths represent people or tax returns.", className="panel-subtitle")], className="panel-heading"),
                        html.Div([
                            dcc.RadioItems(id="flow-direction", options=[{"label": "Inflow", "value": "in"}, {"label": "Outflow", "value": "out"}], value="in", inline=True, className="segmented"),
                            dcc.RadioItems(id="flow-metric", options=[{"label": "People covered", "value": "people"}, {"label": "Tax returns", "value": "returns"}], value="people", inline=True, className="radio-group"),
                            dcc.Dropdown(id="flow-top-n", options=[{"label": f"Top {v}", "value": v} for v in [5, 8, 12]], value=5, clearable=False, searchable=False, className="top-n"),
                        ], className="flow-controls"),
                        graph("flow-sankey"), html.P(id="flow-note", className="chart-note"),
                    ], className="panel flow-panel"),
                    html.Div([
                        html.Div([html.H3("AGI balance by county connection"), html.P("Largest absolute differences for connections disclosed in both directions.", className="panel-subtitle")], className="panel-heading"),
                        graph("connection-bars"),
                        html.P("The remainder reconciles to the county total, including other and undisclosed connections. An absent direction is not assumed to be zero.", className="chart-note"),
                    ], className="panel"),
                ], className="two-column flows-grid"),
            ], className="dashboard-section deep-dive", id="flows"),

            html.Section([
                heading("FINAL FINDINGS · FULL NATIONAL SAMPLE", "Agreement is common. Divergence has a structure.",
                        "These conclusions refer to all 3,087 eligible counties, independently of the exploration filters."),
                html.Div([
                    html.Article([html.P("01 · GENERAL PATTERN", className="eyebrow"), html.H3(f"{baseline['same_share']:.1%} point in the same direction"),
                        html.P(f"{baseline['same']:,} counties have matching people and AGI balance signs; {baseline['opposite']:,} oppose and {baseline['zero']} have a zero balance.")], className="conclusion-card"),
                    html.Article([html.P("02 · BOUNDARY", className="eyebrow"), html.H3(f"{bands.iloc[0].opposite_share_all_counties_in_band:.1%} → {bands.iloc[-1].opposite_share_all_counties_in_band:.1%} divergence"),
                        html.P("Opposite directions are more common near a balanced people flow: these are the rates for relative balances below 1% and at least 20%, respectively.")], className="conclusion-card"),
                    html.Article([html.P("03 · EXCEPTION STRUCTURE", className="eyebrow"), html.H3(f"{diagnostics.iloc[0].share_of_opposite_sign_counties:.1%}: mean AGI outweighs count"),
                        html.P(f"In {int(diagnostics.iloc[0].counties):,} of the {baseline['opposite']:,} opposite-sign counties, the mean AGI contribution outweighs the opposing return-count contribution. Another {int(diagnostics.iloc[1].counties):,} have opposing people/return-count directions; {int(diagnostics.iloc[2].counties):,} have equal return counts.")], className="conclusion-card"),
                ], className="conclusion-grid"),
                html.P("Scope: one IRS release and matched tax-filing populations. These results describe county migration-related AGI balances, not changes in a county’s entire income, actual cash transfers, migration motives or causal economic effects.", className="limits-note"),
            ], className="dashboard-section conclusion-section", id="conclusions"),
            methods(),
            html.Footer([html.Div([html.Strong("Beyond Net Migration"), html.Span("County aggregates · national patterns · descriptive analysis")]),
                         html.Span("Pandas · Plotly · Dash / IRS SOI 2022–2023")], className="footer"),
        ], className="page"),
        dcc.Download(id="county-download"), dcc.Download(id="comparison-download"),
    ])
