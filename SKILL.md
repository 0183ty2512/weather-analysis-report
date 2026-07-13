---
name: weather-analysis-report
description: Download ERA5 case data and turn ERA5 or other gridded meteorological data into a checked weather-process analysis, diagnostic figures, event catalogue, and Markdown or LaTeX report draft. Use when Codex needs to retrieve pressure-level reanalysis through the CDS API; analyze a rainstorm, Meiyu period, cold wave, typhoon, or other synoptic case; inspect NetCDF data; diagnose multi-level circulation, moisture, wind, and vertical motion; or build a reproducible weather-analysis course report.
---

# Weather Analysis Report

Build the analysis from observations to mechanisms. Keep every conclusion traceable to a figure, statistic, or cited source.

## Workflow

1. Define the event, time window, target region, analysis domain, and candidate weather systems.
2. If data is not yet available, read [references/data-download.md](references/data-download.md), accept the dataset terms in CDS, and build or run a small, area-limited request:

   ```powershell
   python scripts/download_era5.py --dry-run
   python scripts/download_era5.py --mode daily --start 2020-06-01 --end 2020-07-31
   ```

   Keep the personal CDS token in `$HOME/.cdsapirc`; never put it in a script, config, article, or repository.
3. Audit every NetCDF file before analysis:

   ```powershell
   python scripts/inspect_netcdf.py data/file.nc
   ```

4. Read [references/data-contract.md](references/data-contract.md). Map the real coordinate and variable names in a copied config; never silently guess an accumulated precipitation convention.
5. Copy `assets/case-config.example.yml` into the case workspace and edit it. Keep source data outside the skill folder.
6. Run the deterministic quick analysis:

   ```powershell
   python scripts/run_analysis.py path/to/case-config.yml
   ```

7. Read `analysis_summary.json`, `event_catalog.csv`, and all generated figures. Treat the selected case date and active periods as candidates to verify, not automatic scientific truth.
8. Follow [references/diagnostic-playbook.md](references/diagnostic-playbook.md) to interpret each layer and connect the evidence into a mechanism chain.
9. Complete `report.draft.md` or copy `assets/report-template.tex`, replace all prompts, add data citations, and state limitations.
10. Check that dates, units, signs, pressure levels, regions, and figure captions agree across the config, figures, statistics, and prose.

## Minimum evidence chain

- Start from the surface outcome: precipitation, temperature change, wind, pressure, or another observed impact.
- Identify active and inactive periods with an explicit threshold.
- Compare circulation on active and inactive days.
- Diagnose low-level moisture and convergence, mid-level forcing, vertical motion, and upper-level support when the variables exist.
- Use one representative case day for the three-dimensional configuration.
- End with a bounded mechanism statement and explicit data or method limitations.

Do not infer causality from a single correlation. Do not call a contour a front, jet, trough, or subtropical-high ridge without stating the operational criterion used.

## Bundled resources

- `scripts/download_era5.py`: split a date range into month-sized CDS API jobs for daily statistics or selected hourly pressure-level fields.
- `scripts/inspect_netcdf.py`: write a compact JSON inventory of dimensions, variables, units, coordinate ranges, and time coverage.
- `scripts/run_analysis.py`: generate a precipitation timeline, event catalogue, strong/weak 500 hPa composites, case-day 850/500/200 hPa panels, statistics, and a report draft.
- `assets/case-config.example.yml`: reusable case configuration based on the 2020 Meiyu workflow.
- `assets/report-template.md`: report skeleton organized from event facts to three-dimensional mechanism.
- `assets/report-template.tex`: self-contained Chinese XeLaTeX report template with figure fallbacks and reproducibility fields.
- `references/data-download.md`: official ERA5/CPC entry points, CDS API setup, daily-versus-hourly selection, and failure recovery.
- `references/data-contract.md`: variable, unit, coordinate, and precipitation-handling rules.
- `references/diagnostic-playbook.md`: interpretation sequence and quality gates.

If a required variable is missing, let the script skip that diagnostic, record the gap, and narrow the conclusion. Never fabricate a substitute field.
