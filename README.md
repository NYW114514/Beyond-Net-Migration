# Beyond Net Migration

An interactive **Plotly Dash** dashboard exploring US county-to-county migration and the reported income of incoming and outgoing groups. The fixed IRS SOI 2022–2023 release is included, so normal use needs no API key, data download, or internet connection.

## Run

### Online version for the instructor (Mac or Windows)

**Dashboard:** https://beyond-net-migration.onrender.com

**Downloads:** [source and Windows portable edition](https://github.com/NYW114514/Beyond-Net-Migration/releases/tag/v1.0.0).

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

- Select a county using the searchable selector, a case button, or a point in the national scatterplot. Its KPIs, income comparison, flow diagram, contribution bars and waterfall update together.
- Filter the national comparison by state, sign pattern and minimum combined tax returns. Switch between signed-log and linear axes. Comparison filters do not change the county profile.
- Switch the flow diagram between inflow/outflow and people/tax returns, and choose how many named connections to show.
- Export the selected county as a ZIP containing its summary, named flows and definitions. Export the filtered national comparison as CSV. Plotly hover details retain original values.

## Research questions

1. Where do the signs of net people covered and the AGI difference disagree?
2. Which county connections contribute to the selected county's comparison?
3. How do tax-return count and mean AGI differences combine to produce the total AGI difference?

The default Miami-Dade case contrasts with San Francisco, Santa Clara, San Mateo and Alameda. All four Bay Area cases have negative people and AGI balances in this release; the app preserves that result.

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
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
```

To explicitly refresh the fixed IRS release from its public source, run `prepare_data.py --download` with network access. Re-run the checks afterward because IRS may revise files.

Tests verify the Miami-Dade benchmark, currency conversion, full-sample decomposition reconciliation, suppression, mirrored records, flow conservation, selected-case behavior, Dash callback responses and exports.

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
