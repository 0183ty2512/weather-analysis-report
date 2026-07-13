---
name: weather-analysis-report
description: Turn ERA5 or other gridded meteorological data into a checked weather-process analysis, diagnostic figures, event catalogue, and report draft. Use when Codex needs to analyze a rainstorm, Meiyu period, cold wave, typhoon, or other synoptic case; inspect NetCDF data; identify active periods; compare strong and weak days; diagnose multi-level circulation, moisture, wind, and vertical motion; or build a weather-analysis course report from a configurable workflow.
---

# Weather Analysis Report

Build the analysis from observations to mechanisms. Keep every conclusion traceable to a figure, statistic, or cited source.

## Workflow

1. Define the event, time window, target region, analysis domain, and candidate weather systems.
2. Audit every NetCDF file before analysis:

   ```powershell
   python scripts/inspect_netcdf.py data/file.nc
   ```

3. Read [references/data-contract.md](references/data-contract.md). Map the real coordinate and variable names in a copied config; never silently guess an accumulated precipitation convention.
4. Copy `assets/case-config.example.yml` into the case workspace and edit it. Keep source data outside the skill folder.
5. Run the deterministic quick analysis:

   ```powershell
   python scripts/run_analysis.py path/to/case-config.yml
   ```

6. Read `analysis_summary.json`, `event_catalog.csv`, and all generated figures. Treat the selected case date and active periods as candidates to verify, not automatic scientific truth.
7. Follow [references/diagnostic-playbook.md](references/diagnostic-playbook.md) to interpret each layer and connect the evidence into a mechanism chain.
8. Complete `report.draft.md`, replace all bracketed prompts, add data citations, and state limitations.
9. Check that dates, units, signs, pressure levels, regions, and figure captions agree across the config, figures, statistics, and prose.

## Minimum evidence chain

- Start from the surface outcome: precipitation, temperature change, wind, pressure, or another observed impact.
- Identify active and inactive periods with an explicit threshold.
- Compare circulation on active and inactive days.
- Diagnose low-level moisture and convergence, mid-level forcing, vertical motion, and upper-level support when the variables exist.
- Use one representative case day for the three-dimensional configuration.
- End with a bounded mechanism statement and explicit data or method limitations.

Do not infer causality from a single correlation. Do not call a contour a front, jet, trough, or subtropical-high ridge without stating the operational criterion used.

## Bundled resources

- `scripts/inspect_netcdf.py`: write a compact JSON inventory of dimensions, variables, units, coordinate ranges, and time coverage.
- `scripts/run_analysis.py`: generate a precipitation timeline, event catalogue, strong/weak 500 hPa composites, case-day 850/500/200 hPa panels, statistics, and a report draft.
- `assets/case-config.example.yml`: reusable case configuration based on the 2020 Meiyu workflow.
- `assets/report-template.md`: report skeleton organized from event facts to three-dimensional mechanism.
- `references/data-contract.md`: variable, unit, coordinate, and precipitation-handling rules.
- `references/diagnostic-playbook.md`: interpretation sequence and quality gates.

If a required variable is missing, let the script skip that diagnostic, record the gap, and narrow the conclusion. Never fabricate a substitute field.
