# Data contract

Read this file after inspecting the input datasets and before editing the case config.

## Required coordinates

The pressure-level file must expose time, pressure level, latitude, and longitude coordinates. Coordinate names are configurable. Pressure values must be in hPa. Latitude may ascend or descend. Longitude may use either `-180..180` or `0..360`, but the configured boxes must use the same convention as the file.

## Diagnostic variables

| Role | Common ERA5 name | Expected dimensions | Expected unit |
|---|---|---|---|
| Geopotential | `z` | time, level, lat, lon | m2 s-2 |
| Zonal wind | `u` | time, level, lat, lon | m s-1 |
| Meridional wind | `v` | time, level, lat, lon | m s-1 |
| Vertical velocity | `w` | time, level, lat, lon | Pa s-1 |
| Specific humidity | `q` | time, level, lat, lon | kg kg-1 |
| Daily precipitation | `precip` | time, lat, lon | mm day-1 or daily mm |

The script converts geopotential to geopotential height by dividing by standard gravity when `geopotential_is_height` is false. It displays specific humidity in g kg-1 while retaining the source values in kg kg-1.

## Precipitation rule

Use a daily precipitation product when possible. If the source is accumulated ERA5 total precipitation, determine whether each time step is a running accumulation, a forecast-step accumulation, or a period total before selecting `sum` or `mean`. A wrong reduction can create false peaks. Record the convention in the report.

Set `precipitation.daily_reduction` to:

- `mean` for one already-daily value per date or repeated daily fields;
- `sum` for non-overlapping subdaily interval totals;
- `max` only for a running accumulation that resets each day and has been verified.

## Time and subsetting

Convert timestamps using the file's calendar and units. Subset to the configured date range before averaging. The quick workflow uses daily means for instantaneous pressure-level fields.

## Missing values

Respect NetCDF masks and `_FillValue`. Do not replace missing meteorological data with zero. If a diagnostic lacks coverage, skip it and list the limitation.

## Reproducibility record

For every case, preserve:

- dataset title, provider, URL, access date, and version;
- exact time range and spatial boxes;
- coordinate and variable mapping;
- pressure levels and unit conversions;
- event threshold, minimum duration, and manually chosen case day;
- script version or commit hash.
