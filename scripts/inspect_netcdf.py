#!/usr/bin/env python3
"""Inspect a NetCDF file and emit a compact, shareable JSON inventory."""

from __future__ import annotations

import argparse
import json
import os
from contextlib import contextmanager
from pathlib import Path

import numpy as np
from netCDF4 import Dataset, num2date


@contextmanager
def open_dataset(path: Path):
    """Open Unicode Windows paths through their local filename."""
    path = path.resolve()
    previous = Path.cwd()
    try:
        os.chdir(path.parent)
        dataset = Dataset(path.name)
    finally:
        os.chdir(previous)
    try:
        yield dataset
    finally:
        dataset.close()


def scalar(value):
    if isinstance(value, np.generic):
        return value.item()
    return value


def coordinate_summary(var):
    if var.ndim != 1 or var.size == 0:
        return None
    values = np.ma.asarray(var[:])
    valid = values.compressed()
    if not valid.size:
        return None
    summary = {"count": int(valid.size)}
    if np.issubdtype(valid.dtype, np.number):
        summary.update({"first": scalar(valid[0]), "last": scalar(valid[-1]),
                        "min": scalar(valid.min()), "max": scalar(valid.max())})
    return summary


def inspect(path: Path):
    with open_dataset(path) as ds:
        result = {
            "file": str(path.resolve()),
            "format": ds.file_format,
            "dimensions": {name: len(dim) for name, dim in ds.dimensions.items()},
            "global_attributes": {name: str(getattr(ds, name)) for name in ds.ncattrs()},
            "variables": {},
        }
        for name, var in ds.variables.items():
            item = {
                "dimensions": list(var.dimensions),
                "shape": list(var.shape),
                "dtype": str(var.dtype),
                "units": getattr(var, "units", None),
                "long_name": getattr(var, "long_name", None),
                "standard_name": getattr(var, "standard_name", None),
            }
            summary = coordinate_summary(var)
            if summary:
                item["coordinate_summary"] = summary
            if name.lower() in {"time", "valid_time", "date"} and hasattr(var, "units"):
                try:
                    values = np.ma.asarray(var[:]).compressed()
                    dates = num2date([values[0], values[-1]], var.units,
                                    getattr(var, "calendar", "standard"),
                                    only_use_cftime_datetimes=False)
                    item["decoded_range"] = [str(dates[0]), str(dates[1])]
                except Exception as exc:
                    item["decode_warning"] = str(exc)
            result["variables"][name] = item
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--output", type=Path, help="Write JSON to this path")
    args = parser.parse_args()
    payload = json.dumps(inspect(args.file), ensure_ascii=False, indent=2)
    if args.output:
        args.output.write_text(payload + "\n", encoding="utf-8")
        print(args.output.resolve())
    else:
        print(payload)


if __name__ == "__main__":
    main()
