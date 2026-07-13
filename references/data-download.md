# Data download

Read this file when the case data is missing or the user asks for a reproducible download request.

## Official entry points

- CDS API setup: <https://cds.climate.copernicus.eu/how-to-api>
- ERA5 hourly pressure levels: <https://cds.climate.copernicus.eu/datasets/reanalysis-era5-pressure-levels>
- ERA5 daily pressure-level statistics: <https://cds.climate.copernicus.eu/datasets/derived-era5-pressure-levels-daily-statistics>
- ERA5 hourly single levels: <https://cds.climate.copernicus.eu/datasets/reanalysis-era5-single-levels>
- ERA5 daily single-level statistics: <https://cds.climate.copernicus.eu/datasets/derived-era5-single-levels-daily-statistics>
- NOAA CPC global daily precipitation description: <https://psl.noaa.gov/data/gridded/data.cpc.globalprecip.html>
- NOAA CPC annual NetCDF directory: <https://downloads.psl.noaa.gov/Datasets/cpc_global_precip/>

Prefer the normal pressure-level and single-level catalogue entries. Use the complete ERA5 archive only when the convenient catalogue does not expose a required model-level or native-grid field.

## CDS API setup

1. Register or sign in to CDS.
2. Open each dataset page and accept its terms manually.
3. Copy the personal access token shown at <https://cds.climate.copernicus.eu/how-to-api> into `$HOME/.cdsapirc`:

   ```yaml
   url: https://cds.climate.copernicus.eu/api
   key: YOUR-PERSONAL-ACCESS-TOKEN
   ```

4. Install the current client:

   ```powershell
   python -m pip install "cdsapi>=0.7.7"
   ```

Never paste a CDS token into a Python file, case config, notebook, article, shell history, or Git repository.

## Choose daily or hourly

Use `--mode daily` when the report needs daily-mean pressure-level fields. The official daily product calculates the statistic during retrieval from 1-, 3-, or 6-hourly input. For a true UTC daily mean, keep `--frequency 1_hourly`.

Use `--mode hourly` when the report needs synoptic snapshots or manual daily processing. The default example requests 00 and 12 UTC only to reduce data volume. Their average is a two-time sample, not a true 24-hour daily mean.

## Reusable request

Preview the request without credentials or network traffic:

```powershell
python scripts/download_era5.py --dry-run
```

Download true daily means for the 2020 Meiyu example:

```powershell
python scripts/download_era5.py `
  --mode daily `
  --start 2020-06-01 --end 2020-07-31 `
  --area 55 70 15 140 `
  --levels 850 500 200 `
  --output-dir data/era5-daily
```

Download 00/12 UTC synoptic snapshots instead:

```powershell
python scripts/download_era5.py `
  --mode hourly `
  --start 2020-06-01 --end 2020-07-31 `
  --times 00:00 12:00 `
  --output-dir data/era5-hourly
```

The area order required by CDS is `north west south east`. Restricting the date range, region, variables, levels, and times is the main way to reduce queue time and file size. The script splits requests by calendar month so a failed job can be retried without restarting the whole period.

## Common failures

- `401` or `404`: replace credentials with the token and API URL currently shown on the official setup page; old CDS credentials are incompatible.
- `403`: sign in to the dataset page and accept its current terms.
- Request stays queued: reduce the area or variables and keep month-sized jobs.
- Downloaded daily output is a ZIP: the post-processed daily product returns NetCDF files in a ZIP archive, often one file per variable.
- Wrong dates or empty fields: inspect the downloaded file before analysis and verify the calendar, coordinate names, pressure levels, and missing values.
- Precipitation totals look too large: verify whether the source contains hourly increments, forecast accumulations, or an already aggregated daily sum before reducing it again.
