#!/usr/bin/env python3
"""Build or submit small, month-sized ERA5 pressure-level CDS requests."""

from __future__ import annotations

import argparse
import calendar
import json
from dataclasses import asdict, dataclass
from datetime import date
from pathlib import Path

DEFAULT_VARIABLES = [
    "geopotential",
    "u_component_of_wind",
    "v_component_of_wind",
    "vertical_velocity",
    "specific_humidity",
]


@dataclass
class Job:
    dataset: str
    request: dict
    target: str


def month_starts(start: date, end: date):
    year, month = start.year, start.month
    while (year, month) <= (end.year, end.month):
        yield year, month
        month += 1
        if month == 13:
            year, month = year + 1, 1


def month_days(year: int, month: int, start: date, end: date):
    first = max(start, date(year, month, 1))
    last = min(end, date(year, month, calendar.monthrange(year, month)[1]))
    return [f"{day:02d}" for day in range(first.day, last.day + 1)]


def validate(args):
    start, end = date.fromisoformat(args.start), date.fromisoformat(args.end)
    if start > end:
        raise ValueError("--start must not be after --end")
    north, west, south, east = args.area
    if north <= south or east <= west:
        raise ValueError("--area order is north west south east")
    if not args.variables or not args.levels:
        raise ValueError("At least one variable and pressure level are required")
    return start, end


def build_jobs(args):
    start, end = validate(args)
    output_dir = Path(args.output_dir)
    jobs = []
    for year, month in month_starts(start, end):
        common = {
            "product_type": "reanalysis",
            "variable": args.variables,
            "year": str(year),
            "month": f"{month:02d}",
            "day": month_days(year, month, start, end),
            "pressure_level": [str(level) for level in args.levels],
            "area": args.area,
        }
        if args.mode == "daily":
            dataset = "derived-era5-pressure-levels-daily-statistics"
            request = {
                **common,
                "daily_statistic": args.daily_statistic,
                "time_zone": args.time_zone,
                "frequency": args.frequency,
            }
            suffix = "zip"
        else:
            dataset = "reanalysis-era5-pressure-levels"
            request = {
                **common,
                "time": args.times,
                "data_format": args.data_format,
                "download_format": "unarchived",
            }
            suffix = "nc" if args.data_format == "netcdf" else "grib"
        target = output_dir / f"era5_{args.mode}_{year}{month:02d}.{suffix}"
        jobs.append(Job(dataset, request, str(target)))
    return jobs


def submit(jobs, overwrite=False):
    try:
        import cdsapi
    except ImportError as exc:
        raise RuntimeError('Install the client with: python -m pip install "cdsapi>=0.7.7"') from exc
    client = cdsapi.Client()
    for job in jobs:
        target = Path(job.target)
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists() and not overwrite:
            print(f"SKIP existing file: {target}")
            continue
        print(f"RETRIEVE {job.dataset} -> {target}")
        client.retrieve(job.dataset, job.request).download(str(target))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=["daily", "hourly"], default="daily")
    parser.add_argument("--start", default="2020-06-01", help="ISO date")
    parser.add_argument("--end", default="2020-07-31", help="ISO date")
    parser.add_argument("--area", type=float, nargs=4, metavar=("N", "W", "S", "E"),
                        default=[55, 70, 15, 140])
    parser.add_argument("--levels", nargs="+", type=int, default=[850, 500, 200])
    parser.add_argument("--variables", nargs="+", default=DEFAULT_VARIABLES)
    parser.add_argument("--daily-statistic", choices=["daily_mean", "daily_minimum", "daily_maximum"],
                        default="daily_mean")
    parser.add_argument("--frequency", choices=["1_hourly", "3_hourly", "6_hourly"],
                        default="1_hourly")
    parser.add_argument("--time-zone", default="utc+00:00")
    parser.add_argument("--times", nargs="+", default=["00:00", "12:00"])
    parser.add_argument("--data-format", choices=["netcdf", "grib"], default="netcdf")
    parser.add_argument("--output-dir", default="data/era5")
    parser.add_argument("--dry-run", action="store_true", help="Print requests without network access")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()
    jobs = build_jobs(args)
    if args.dry_run:
        print(json.dumps([asdict(job) for job in jobs], ensure_ascii=False, indent=2))
    else:
        submit(jobs, args.overwrite)


if __name__ == "__main__":
    main()
