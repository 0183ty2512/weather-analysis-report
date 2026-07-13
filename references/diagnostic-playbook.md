# Diagnostic playbook

## 1. Establish the event

Plot the target-region daily impact variable first. Describe total amount, peak date, active periods, and dry or weak intervals. State the threshold used to define active days. A percentile threshold is a within-case classification, not a climatological anomaly.

## 2. Compare active and inactive circulation

At 500 hPa, compare geopotential height and wind composites. Look for repeatable differences in ridge position, trough activity, steering flow, and shear. Do not label a statistical anomaly unless a climatology or significance test exists.

## 3. Diagnose low-level supply

At 850 hPa, examine specific humidity and wind together. Ask whether moist inflow reaches the target region, whether a wind-speed maximum forms a plausible low-level jet, and whether the moisture axis and convergence zone align with the event. Wind speed alone does not prove moisture transport; use humidity and direction together.

## 4. Diagnose ascent and triggering

At 500 hPa, negative pressure vertical velocity normally indicates ascent. Verify the sign and unit from metadata. Check spatial overlap between ascent, the target region, and precipitation. Treat overlap as process consistency, not sole proof of causation.

## 5. Diagnose upper-level support

At 200 hPa, inspect the flow and jet configuration when available. Compute or show divergence only when grid spacing and spherical derivatives are handled correctly. Otherwise describe the flow qualitatively and avoid claiming measured divergence.

## 6. Build the three-dimensional configuration

Choose a representative day after reviewing the event catalogue and maps. Connect the layers in physical order:

`moisture supply → low-level convergence or frontogenesis → mid-level forcing → ascent → precipitation`, with upper-level outflow as supporting evidence when demonstrated.

## 7. Write bounded conclusions

Each main conclusion must cite at least one figure or statistic. Separate:

- direct measurements from the dataset;
- diagnostic calculations;
- weather-system interpretation;
- unresolved uncertainty.

## Quality gates

- The target box lies within every source grid.
- Requested levels exist and are matched by value, not array position.
- Geopotential and precipitation units are converted correctly.
- The date labels align with daily aggregation.
- Active/weak composites contain enough days and their sample sizes are reported.
- Vector thinning preserves the pattern without hiding extrema.
- Color bars include units and upward motion uses the verified sign.
- The report does not claim climate anomaly from a single-year window.
- The conclusion names limitations such as temporal resolution, absent surface observations, no climatology, or diagnostic proxies.
