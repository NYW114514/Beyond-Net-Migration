# Beyond Net Migration

An interactive **Plotly Dash** dashboard studying the relationship between county-level net migration and migration-related reported AGI balances. The study uses county aggregates throughout: national agreement, the boundary of that agreement, and the statistical structure of exceptions. The fixed IRS SOI 2022–2023 release is included, so local use needs no API key, data download, or internet connection.

## Run

### Online version for the instructor (Mac or Windows)

**Dashboard:** https://beyond-net-migration.onrender.com

**Downloads:** [source and Windows portable edition](https://github.com/NYW114514/Beyond-Net-Migration/releases/latest).

This is a **Plotly Dash** app. Render can host its Flask/WSGI server directly; Streamlit Community Cloud runs `streamlit run` and is not the deployment target for this project.

[Deploy this repository to Render](https://render.com/deploy?repo=https://github.com/NYW114514/Beyond-Net-Migration)

For a fresh deployment, in Render choose **New > Blueprint**, connect `NYW114514/Beyond-Net-Migration`, and use the included `render.yaml`. Review that the service plan is **Free**. The Blueprint specifies:

- Python: 3.13, from `.python-version`.
- Build: `pip install -r requirements-web.txt`.
- Start: `gunicorn --config gunicorn.conf.py app:server`.
- Health check: `/health`.
- One worker with two threads to avoid loading multiple copies of the dataset on a small instance.

No API keys or database are needed. Data and chart assets are in the repository. The browser is the instructor's only requirement. Free Render services sleep after 15 minutes without traffic and typically take about a minute to wake; open the live app before presenting. See [Render free service behavior](https://render.com/docs/free).

GitHub Actions checks the project on Linux, including the Gunicorn configuration, HTTP assets and a live county-selection callback. The online deployment is verified only when Render has actually built and served it successfully; configuration files alone do not establish a live URL.

### Repository and downloadable deliverables

The repository keeps source, tests, original IRS CSVs, methodology and deployment configuration. The Windows portable ZIP belongs in **GitHub Releases** as an optional download; `dist/`, local virtual environments and build outputs are excluded from Git history. The online app is the primary entry point for a Mac instructor.

### Teacher / Windows portable edition

Use `dist/Beyond-Net-Migration-Windows-x64.zip`: extract the entire folder, then double-click **Beyond Net Migration.exe**. Keep `_internal` beside the EXE and keep the console window open during use. This Windows x64 edition includes Python, dependencies, IRS data and chart assets; it needs no package installation or internet access. The source-only ZIP below remains available for code review.

### Source / development edition

On Windows, install Python 3.10 or newer if it is not already available (tested with Python 3.13), then double-click **Start Dashboard.cmd**. On first run, the launcher creates a `.venv` in this project folder and installs the pinned packages from `requirements.txt`. This first setup requires internet access and may take a few minutes. Later launches check and reuse that environment.

After setup, it opens the dashboard at <http://127.0.0.1:8050>. Keep its console open while using the app; press Ctrl+C to stop it. The ZIP contains source and data, not a prebuilt Python environment or a standalone Windows executable. Each separately extracted copy sets up its own environment.

For a fresh checkout:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

Open <http://127.0.0.1:8050>. To use another port, run `app.py --port 8051`.

`requirements-lock.txt` records the exact environment used for validation, including test dependencies.

## Explore

- Read the data definitions and preparation, then RQ1 agreement, RQ2 relative-balance bands, RQ3 exception diagnostics, county cases and the final findings, in that order.
- State and minimum combined tax returns filter all three research modules, including their explicit findings and denominators. Reset restores the national analysis.
- The scatter's pattern and axis controls affect only that plot and its CSV download; selecting opposite-sign points never conditions the RQ2 or RQ3 denominators on that outcome.
- Select a county using the searchable selector, a case button, or a point in the national scatterplot. Its KPIs, diagnostic explanation, income comparison and waterfall update together. National filters and county selection are independent.
- Switch the flow diagram between inflow/outflow and people/tax returns, and choose how many named connections to show.
- Export the selected county as a ZIP containing its summary, named flows and definitions. Export the filtered national comparison as CSV. Plotly hover details retain original values.

## Research questions

**Background:** Migration redistributes people associated with reported income across counties. This project compares the direction of county-level people and AGI balances; it does not estimate changes in an entire county's income or causal economic impacts. Per-return averages and people per return are explanatory aggregate variables, not individual-level research outcomes.

1. **Agreement:** How often do county people and AGI balances have the same direction? **2,534 of 3,087 counties (82.1%) agree; 545 (17.7%) oppose; 8 (0.3%) have a zero people balance.** Percentages are rounded independently.
2. **Boundary:** How does divergence vary with relative migration imbalance, `abs(in_people - out_people) / (in_people + out_people)`? **Opposite-sign rates fall from 42.4% in the below-1% band to 0.7% in the at-least-20% band in the full sample.** This is a within-release descriptive association, not validated prediction or causation.
3. **Structure:** What distinguishes the 545 opposite-sign counties? **349 (64.0%) have matching people/return-count directions but an opposing, larger mean-AGI contribution; 188 (34.5%) have opposing people/return-count directions with AGI agreeing with return counts; 8 (1.5%) have equal return counts.** The three groups must not be given one universal explanation.

| Relative migration imbalance | Counties | Opposite signs | Within-band rate |
| --- | ---: | ---: | ---: |
| Below 1% | 314 | 133 | 42.4% |
| 1% to below 5% | 1,074 | 296 | 27.6% |
| 5% to below 10% | 857 | 92 | 10.7% |
| 10% to below 20% | 690 | 23 | 3.3% |
| At least 20% | 152 | 1 | 0.7% |

The ratio denominator is gross people covered by migration returns, not resident population. Each band includes its zero balances; diagnostics use only opposite-sign counties. Filtering can produce small groups or non-monotonic rates, so the app updates findings instead of reusing the national conclusion.

The four quadrant examples are the counties with the largest combined return counts in their respective patterns: Maricopa, Los Angeles, Broward and Tarrant. This selection rule illustrates high-volume cases, not representative averages. Miami-Dade remains an **extreme exception**: it is the only opposite-sign county among the 152 with relative migration imbalance of at least 20%. Its incoming mean AGI per return is 64.4% higher than its outgoing mean. Its detailed flows do not establish a national mechanism. Santa Clara provides an optional local comparison.

`RESEARCH_PLAN.txt` records the Chinese research rationale; `PRESENTATION_SCRIPT.txt` provides an English speaking script with Chinese operation cues. The dashboard contains the source, preparation steps, findings and limitations for a continuous browser-based presentation.
The oral presentation explains indicator definitions and the two contribution meanings without deriving equations. The relative-imbalance formula and symmetric decomposition equations remain in collapsed calculation/methodology sections for optional questions.

## Data and interpretation

Source: [IRS SOI 2022–2023 release](https://www.irs.gov/statistics/soi-tax-stats-migration-data-2022-2023), [IRS record layouts](https://www.irs.gov/pub/irs-soi/2223inpublicmigdoc.pdf).

`data/raw/` preserves the two original CSV files. `migration_data.py` rebuilds the metrics directly from these files at startup. `data/processed/` contains reproducible analysis exports and an audit with SHA-256 checksums.

- Use domestic migration subtotal records for county totals. Exclude foreign records, non-migrants and subtotal rows from named county flows.
- Treat `−1` as suppression, not zero. County names and FIPS come from the same IRS release. FIPS identifiers retain leading zeros.
- Use **one canonical flow table**; the two IRS directions mirror the same migration records and are not added together.
- There are 3,143 source county entries, 3,087 eligible comparisons, and 53,614 named domestic flows. Of eligible counties, 545 (17.65%) have opposite signs. This is an unweighted share of counties, not a share of population.
- N1 counts tax returns; N2 counts individuals covered by matched returns. The matched tax-filing population does not represent all residents.
- Raw AGI is in **thousands of dollars**. The app converts it to dollars. AGI comes from the second matched return, generally income earned in tax year 2022, and may include income earned before the move. An AGI difference compares groups' reported income, rather than an actual transfer of money or a causal migration effect.
- A labeled remainder retains flows not shown separately. Connection contributions use pairs disclosed in both directions; an absent direction is not treated as zero.
- Signed-log axes use `sign(x) * log10(1 + abs(x))`, with ticks and hover details in original units.

## Symmetric decomposition

With return counts `Ni`, `No`, and mean AGI per return `mi`, `mo`:

```text
Count contribution = (Ni − No) × (mi + mo) / 2
Mean contribution  = (mi − mo) × (Ni + No) / 2
Their sum          = Ni × mi − No × mo
```

This averages the two replacement orders. It is a descriptive accounting decomposition. The mean may be sensitive to a few large incomes; individual income distributions are unavailable. [Method reference](https://www.census.gov/library/publications/1993/demo/p23-186.html).

## Reproduce and check

```powershell
.\.venv\Scripts\python.exe prepare_data.py
.\.venv\Scripts\python.exe research_audit.py
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
```

To explicitly refresh the fixed IRS release from its public source, run `prepare_data.py --download` with network access. Re-run the checks afterward because IRS may revise files.

`research_audit.py` reconstructs the study from raw IRS data and writes `research_summary.json`, `national_pattern_summary.csv`, `people_imbalance_summary.csv` and `opposite_sign_diagnostics.csv` under `data/processed/`. It shares definitions with the app through `research_metrics.py`.

Tests verify national counts, band denominators and boundaries, all three diagnostic structures, zero/empty scopes, filter independence, case selection rules, the Miami-Dade benchmark, currency conversion, full-sample decomposition reconciliation, suppression, mirrored records, flow conservation, Dash callbacks and exports. `/health` identifies this research revision as `national-v2`; the web smoke check also verifies all three national modules over HTTP.

## Build the portable edition (developer only)

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-build.txt
.\.venv\Scripts\python.exe -m PyInstaller --noconfirm portable.spec
& ".\dist\Beyond-Net-Migration-Windows\Beyond Net Migration.exe" --self-test
.\.venv\Scripts\python.exe package_portable.py
.\.venv\Scripts\python.exe verify_portable.py
```

The standalone entry point serves the Dash app in the bundled process; it does not spawn a system Python interpreter. `--no-browser --port 8067` supports an HTTP smoke check without opening a browser.

The `research_screening/` folder preserves exploratory work predating the final topic. The dashboard uses only the two IRS files in `data/raw/`.
