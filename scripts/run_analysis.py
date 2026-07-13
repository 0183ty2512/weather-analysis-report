#!/usr/bin/env python3
"""Run a configurable, evidence-first quick weather-process analysis."""

from __future__ import annotations

import argparse
import csv
import json
import os
from collections import defaultdict
from contextlib import contextmanager
from datetime import date
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import netCDF4 as nc
import numpy as np
import yaml

G = 9.80665


@contextmanager
def open_dataset(path: Path):
    """Open Unicode Windows paths through their local filename."""
    path = path.resolve()
    previous = Path.cwd()
    try:
        os.chdir(path.parent)
        dataset = nc.Dataset(path.name)
    finally:
        os.chdir(previous)
    try:
        yield dataset
    finally:
        dataset.close()


def as_float(array):
    return np.ma.filled(np.ma.asarray(array), np.nan).astype(np.float32)


def resolve(base: Path, value: str) -> Path:
    path = Path(value)
    return path if path.is_absolute() else (base / path).resolve()


def decode_dates(time_var):
    values = nc.num2date(
        time_var[:], time_var.units, getattr(time_var, "calendar", "standard"),
        only_use_cftime_datetimes=False,
    )
    return [date(int(v.year), int(v.month), int(v.day)) for v in values]


def box_indices(values, bounds, label):
    lo, hi = sorted(float(x) for x in bounds)
    idx = np.where((values >= lo) & (values <= hi))[0]
    if not len(idx):
        raise ValueError(f"{label} box {bounds} does not intersect coordinate range "
                         f"{float(values.min())}..{float(values.max())}")
    return idx


def time_indices(dates, start, end):
    idx = np.array([i for i, d in enumerate(dates) if start <= d <= end], dtype=int)
    if not len(idx):
        raise ValueError(f"No timestamps fall between {start} and {end}")
    return idx


def read_subset(var, selection, canonical_dims):
    key = []
    for dim in var.dimensions:
        chosen = selection.get(dim)
        if chosen is None:
            key.append(slice(None))
        elif len(chosen) and np.all(np.diff(chosen) == 1):
            key.append(slice(int(chosen[0]), int(chosen[-1]) + 1))
        else:
            key.append(chosen.tolist())
    data = as_float(var[tuple(key)])
    present = [d for d in canonical_dims if d in var.dimensions]
    if set(present) != set(var.dimensions):
        extras = [d for d in var.dimensions if d not in canonical_dims]
        raise ValueError(f"Unsupported dimensions for {var.name}: {extras}")
    axes = [var.dimensions.index(d) for d in present]
    return np.transpose(data, axes), present


def daily_reduce(data, source_dates, method="mean"):
    groups = defaultdict(list)
    for i, day in enumerate(source_dates):
        groups[day].append(i)
    days = sorted(groups)
    reduced = []
    reducer = {"mean": np.nanmean, "sum": np.nansum, "max": np.nanmax}.get(method)
    if reducer is None:
        raise ValueError(f"Unsupported daily reduction: {method}")
    for day in days:
        reduced.append(reducer(data[groups[day]], axis=0))
    return days, np.asarray(reduced, dtype=np.float32)


def area_mean(data, latitudes):
    weights = np.cos(np.deg2rad(latitudes)).astype(float)[:, None]
    valid = np.isfinite(data)
    weighted = np.where(valid, data * weights[None, :, :], 0.0)
    denominator = np.where(valid, weights[None, :, :], 0.0).sum(axis=(1, 2))
    return weighted.sum(axis=(1, 2)) / np.where(denominator == 0, np.nan, denominator)


def group_consecutive(indices, min_days):
    indices = sorted(int(i) for i in indices)
    groups, current = [], []
    for idx in indices:
        if not current or idx == current[-1] + 1:
            current.append(idx)
        else:
            if len(current) >= min_days:
                groups.append(current)
            current = [idx]
    if len(current) >= min_days:
        groups.append(current)
    return groups


def level_position(level_values, wanted):
    pos = int(np.argmin(np.abs(level_values - wanted)))
    if abs(float(level_values[pos]) - float(wanted)) > 1.0:
        raise ValueError(f"Requested {wanted} hPa but nearest level is {level_values[pos]} hPa")
    return pos


def setup_axis(ax, lon, lat, title):
    ax.set_title(title, fontsize=11)
    ax.set_xlim(float(lon.min()), float(lon.max()))
    ax.set_ylim(float(lat.min()), float(lat.max()))
    ax.set_xlabel("Longitude (deg)")
    ax.set_ylabel("Latitude (deg)")
    ax.grid(color="#cbd5e1", linewidth=0.4, alpha=0.6)


def add_wind(ax, lon, lat, u, v, stride):
    step = max(1, int(stride))
    ax.quiver(lon[::step], lat[::step], u[::step, ::step], v[::step, ::step],
              color="#243447", scale=450, width=0.0022, alpha=0.85)


def save_timeline(path, days, precip, active_threshold, events, omega=None):
    fig, ax = plt.subplots(figsize=(12, 5.4))
    colors = np.where(precip >= active_threshold, "#1677a6", "#9ecae1")
    ax.bar(days, precip, color=colors, width=0.82, label="Target-region precipitation")
    ax.axhline(active_threshold, color="#d97706", linestyle="--", linewidth=1.5,
               label=f"Active threshold: {active_threshold:.1f} mm")
    for group in events:
        ax.axvspan(days[group[0]], days[group[-1]], color="#f59e0b", alpha=0.12)
    ax.set_ylabel("Precipitation (mm/day)")
    ax.set_title("Daily precipitation and diagnosed active periods")
    ax.xaxis.set_major_locator(mdates.AutoDateLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%m-%d"))
    if omega is not None and np.isfinite(omega).any():
        ax2 = ax.twinx()
        ax2.plot(days, omega, color="#7c3aed", linewidth=1.2, alpha=0.8,
                 label="500 hPa omega")
        ax2.set_ylabel("Omega (Pa/s; negative = ascent)", color="#7c3aed")
    ax.grid(axis="y", color="#dbe5ed", linewidth=0.7)
    ax.legend(loc="upper left", frameon=False)
    fig.autofmt_xdate()
    fig.tight_layout()
    fig.savefig(path, dpi=220)
    plt.close(fig)


def save_500_composites(path, lon, lat, z, u, v, active, weak, stride):
    a_z, w_z = np.nanmean(z[active], axis=0), np.nanmean(z[weak], axis=0)
    a_u, a_v = np.nanmean(u[active], axis=0), np.nanmean(v[active], axis=0)
    w_u, w_v = np.nanmean(u[weak], axis=0), np.nanmean(v[weak], axis=0)
    panels = [(a_z, a_u, a_v, f"Active days (n={len(active)})"),
              (w_z, w_u, w_v, f"Weak days (n={len(weak)})")]
    fig, axes = plt.subplots(1, 3, figsize=(16, 5.2), sharex=True, sharey=True)
    levels = np.linspace(np.nanpercentile(np.r_[a_z.ravel(), w_z.ravel()], 3),
                         np.nanpercentile(np.r_[a_z.ravel(), w_z.ravel()], 97), 16)
    for ax, (field, uu, vv, title) in zip(axes[:2], panels):
        cf = ax.contourf(lon, lat, field, levels=levels, cmap="YlGnBu")
        ax.contour(lon, lat, field, levels=levels[::2], colors="#334155", linewidths=0.55)
        add_wind(ax, lon, lat, uu, vv, stride)
        setup_axis(ax, lon, lat, title)
    diff = a_z - w_z
    lim = float(np.nanpercentile(np.abs(diff), 97)) or 1.0
    cf3 = axes[2].contourf(lon, lat, diff, levels=np.linspace(-lim, lim, 17),
                           cmap="RdBu_r", extend="both")
    add_wind(axes[2], lon, lat, a_u - w_u, a_v - w_v, stride)
    setup_axis(axes[2], lon, lat, "Active minus weak")
    fig.colorbar(cf, ax=axes[:2], orientation="horizontal", fraction=0.07, pad=0.12,
                 label="500 hPa geopotential height (gpm)")
    fig.colorbar(cf3, ax=axes[2], orientation="horizontal", fraction=0.07, pad=0.12,
                 label="Height difference (gpm)")
    fig.suptitle("500 hPa circulation composites", fontsize=14)
    fig.subplots_adjust(left=0.06, right=0.98, top=0.88, bottom=0.22, wspace=0.12)
    fig.savefig(path, dpi=220)
    plt.close(fig)


def save_case_850(path, lon, lat, q, u, v, day_label, stride):
    fig, ax = plt.subplots(figsize=(9.6, 6.2))
    qg = q * 1000.0
    cf = ax.contourf(lon, lat, qg, levels=16, cmap="YlGnBu", extend="both")
    add_wind(ax, lon, lat, u, v, stride)
    setup_axis(ax, lon, lat, f"850 hPa moisture and wind — {day_label}")
    fig.colorbar(cf, ax=ax, pad=0.02, label="Specific humidity (g/kg)")
    fig.tight_layout()
    fig.savefig(path, dpi=220)
    plt.close(fig)


def save_case_500(path, lon, lat, z, w, day_label):
    fig, ax = plt.subplots(figsize=(9.6, 6.2))
    lim = float(np.nanpercentile(np.abs(w), 98)) or 0.1
    cf = ax.contourf(lon, lat, w, levels=np.linspace(-lim, lim, 17),
                     cmap="RdBu_r", extend="both")
    contours = ax.contour(lon, lat, z, levels=12, colors="#25364a", linewidths=0.75)
    ax.clabel(contours, fontsize=7, inline=True)
    setup_axis(ax, lon, lat, f"500 hPa height and vertical velocity — {day_label}")
    fig.colorbar(cf, ax=ax, pad=0.02, label="Omega (Pa/s; negative = ascent)")
    fig.tight_layout()
    fig.savefig(path, dpi=220)
    plt.close(fig)


def save_three_levels(path, lon, lat, data, positions, case_idx, day_label, stride):
    fig, axes = plt.subplots(1, 3, figsize=(16, 5.2), sharex=True, sharey=True)
    for ax, level in zip(axes, [850, 500, 200]):
        p = positions[level]
        z = data["geopotential"][case_idx, p]
        if level == 850 and "specific_humidity" in data:
            field = data["specific_humidity"][case_idx, p] * 1000.0
            cf = ax.contourf(lon, lat, field, levels=14, cmap="YlGnBu", extend="both")
            label = "q (g/kg)"
        elif level == 500 and "vertical_velocity" in data:
            field = data["vertical_velocity"][case_idx, p]
            lim = float(np.nanpercentile(np.abs(field), 98)) or 0.1
            cf = ax.contourf(lon, lat, field, levels=np.linspace(-lim, lim, 15),
                             cmap="RdBu_r", extend="both")
            label = "omega (Pa/s)"
        else:
            cf = ax.contourf(lon, lat, z, levels=14, cmap="PuBuGn")
            label = "height (gpm)"
        ax.contour(lon, lat, z, levels=10, colors="#334155", linewidths=0.55)
        add_wind(ax, lon, lat, data["u_wind"][case_idx, p],
                 data["v_wind"][case_idx, p], stride)
        setup_axis(ax, lon, lat, f"{level} hPa")
        fig.colorbar(cf, ax=ax, orientation="horizontal", fraction=0.07, pad=0.14, label=label)
    fig.suptitle(f"Three-level circulation configuration — {day_label}", fontsize=14)
    fig.subplots_adjust(left=0.06, right=0.98, top=0.87, bottom=0.22, wspace=0.13)
    fig.savefig(path, dpi=220)
    plt.close(fig)


def render_report(template_path, output_path, cfg, summary):
    text = template_path.read_text(encoding="utf-8")
    target = cfg["regions"]["target"]
    replacements = {
        "REPORT_TITLE": cfg.get("report", {}).get("title", cfg["case"]["name"]),
        "AUTHOR": cfg.get("report", {}).get("author", "") or "[待填写]",
        "START_DATE": cfg["case"]["start"], "END_DATE": cfg["case"]["end"],
        "TARGET_REGION": f"{target['latitude'][0]}–{target['latitude'][1]}°N, "
                         f"{target['longitude'][0]}–{target['longitude'][1]}°E",
        "DATA_SOURCE_NOTE": cfg.get("report", {}).get("data_source_note", "[待填写]"),
        "CASE_NAME": cfg["case"]["name"],
        "TOTAL_PRECIP_MM": f"{summary['precipitation']['total_mm']:.1f}",
        "MAX_PRECIP_MM": f"{summary['precipitation']['max_daily_mm']:.1f}",
        "MAX_PRECIP_DATE": summary["precipitation"]["max_date"],
        "EVENT_PERCENTILE": str(cfg["diagnostics"]["event_percentile"]),
        "ACTIVE_DAY_COUNT": str(summary["events"]["active_day_count"]),
        "EVENT_COUNT": str(len(summary["events"]["periods"])),
        "CASE_DATE": summary["case_date"],
        "CASE_PRECIP_MM": f"{summary['case_precip_mm']:.1f}",
    }
    for key, value in replacements.items():
        text = text.replace("{{" + key + "}}", value)
    output_path.write_text(text, encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", type=Path)
    args = parser.parse_args()
    cfg_path = args.config.resolve()
    cfg = yaml.safe_load(cfg_path.read_text(encoding="utf-8"))
    base = cfg_path.parent
    start = date.fromisoformat(cfg["case"]["start"])
    end = date.fromisoformat(cfg["case"]["end"])
    output = resolve(base, cfg.get("output_dir", "output"))
    figures = output / "figures"
    figures.mkdir(parents=True, exist_ok=True)

    pcfg = cfg["pressure_data"]
    coords = pcfg["coordinates"]
    variables = pcfg["variables"]
    pressure_path = resolve(base, pcfg["path"])
    with open_dataset(pressure_path) as ds:
        dates_all = decode_dates(ds.variables[coords["time"]])
        tidx = time_indices(dates_all, start, end)
        lat_all = np.asarray(ds.variables[coords["latitude"]][:], dtype=float)
        lon_all = np.asarray(ds.variables[coords["longitude"]][:], dtype=float)
        level_all = np.asarray(ds.variables[coords["level"]][:], dtype=float)
        map_box = cfg["regions"]["map"]
        lat_idx = box_indices(lat_all, map_box["latitude"], "Map latitude")
        lon_idx = box_indices(lon_all, map_box["longitude"], "Map longitude")
        requested_levels = [float(x) for x in cfg["diagnostics"]["levels_hpa"]]
        lev_idx = np.array([int(np.argmin(np.abs(level_all - lev))) for lev in requested_levels])
        if any(abs(level_all[i] - lev) > 1 for i, lev in zip(lev_idx, requested_levels)):
            raise ValueError(f"Requested levels {requested_levels}; file levels are {level_all.tolist()}")
        selection = {coords["time"]: tidx, coords["level"]: lev_idx,
                     coords["latitude"]: lat_idx, coords["longitude"]: lon_idx}
        canonical = [coords["time"], coords["level"], coords["latitude"], coords["longitude"]]
        selected_dates = [dates_all[i] for i in tidx]
        data = {}
        missing = []
        for role, name in variables.items():
            if not name or name not in ds.variables:
                missing.append(role)
                continue
            raw, dims = read_subset(ds.variables[name], selection, canonical)
            if dims != canonical:
                raise ValueError(f"{name} must have time, level, latitude, longitude dimensions")
            daily_days, daily = daily_reduce(raw, selected_dates, "mean")
            data[role] = daily
        lat = lat_all[lat_idx]
        lon = lon_all[lon_idx]
        levels = level_all[lev_idx]

    if "geopotential" in data and not pcfg.get("geopotential_is_height", False):
        data["geopotential"] = data["geopotential"] / G
    if not {"geopotential", "u_wind", "v_wind"}.issubset(data):
        raise ValueError("geopotential, u_wind, and v_wind are required")

    prcfg = cfg["precipitation"]
    prcoords = prcfg["coordinates"]
    precip_path = resolve(base, prcfg["path"])
    with open_dataset(precip_path) as ds:
        pdates_all = decode_dates(ds.variables[prcoords["time"]])
        ptidx = time_indices(pdates_all, start, end)
        plat_all = np.asarray(ds.variables[prcoords["latitude"]][:], dtype=float)
        plon_all = np.asarray(ds.variables[prcoords["longitude"]][:], dtype=float)
        target = cfg["regions"]["target"]
        plat_idx = box_indices(plat_all, target["latitude"], "Target latitude")
        plon_idx = box_indices(plon_all, target["longitude"], "Target longitude")
        selection = {prcoords["time"]: ptidx, prcoords["latitude"]: plat_idx,
                     prcoords["longitude"]: plon_idx}
        canonical = [prcoords["time"], prcoords["latitude"], prcoords["longitude"]]
        raw, dims = read_subset(ds.variables[prcfg["variable"]], selection, canonical)
        if dims != canonical:
            raise ValueError("Precipitation variable must have time, latitude, longitude dimensions")
        pselected_dates = [pdates_all[i] for i in ptidx]
        precip_days, precip_daily = daily_reduce(raw, pselected_dates,
                                                  prcfg.get("daily_reduction", "mean"))
        precip_daily *= float(prcfg.get("scale_to_mm", 1.0))
        precip_values = area_mean(precip_daily, plat_all[plat_idx])

    lookup = dict(zip(precip_days, precip_values))
    precip = np.asarray([lookup.get(d, np.nan) for d in daily_days], dtype=float)
    if not np.isfinite(precip).any():
        raise ValueError("No precipitation dates align with the pressure-level data")
    diag = cfg["diagnostics"]
    active_threshold = float(np.nanpercentile(precip, diag["event_percentile"]))
    weak_threshold = float(np.nanpercentile(precip, diag.get("weak_percentile", 25)))
    active = np.where(precip >= active_threshold)[0]
    weak = np.where(precip <= weak_threshold)[0]
    events = group_consecutive(active, int(diag.get("min_event_days", 2)))
    configured_case = cfg["case"].get("case_date", "auto")
    case_day = daily_days[int(np.nanargmax(precip))] if configured_case == "auto" else date.fromisoformat(configured_case)
    if case_day not in daily_days:
        raise ValueError(f"Case date {case_day} is not available")
    case_idx = daily_days.index(case_day)
    positions = {int(round(float(level))): i for i, level in enumerate(levels)}
    for required_level in [850, 500, 200]:
        if required_level not in positions:
            raise ValueError(f"{required_level} hPa is required for the bundled figures")

    omega_series = None
    if "vertical_velocity" in data:
        tlat = box_indices(lat, cfg["regions"]["target"]["latitude"], "Target latitude")
        tlon = box_indices(lon, cfg["regions"]["target"]["longitude"], "Target longitude")
        omega_field = data["vertical_velocity"][:, positions[500]][:, tlat][:, :, tlon]
        omega_series = area_mean(omega_field, lat[tlat])
    save_timeline(figures / "01_precipitation_timeline.png", daily_days, precip,
                  active_threshold, events, omega_series)
    save_500_composites(figures / "02_500hpa_composites.png", lon, lat,
                        data["geopotential"][:, positions[500]],
                        data["u_wind"][:, positions[500]], data["v_wind"][:, positions[500]],
                        active, weak, diag.get("vector_stride", 8))
    if {"specific_humidity", "u_wind", "v_wind"}.issubset(data):
        save_case_850(figures / "03_case_850hpa.png", lon, lat,
                      data["specific_humidity"][case_idx, positions[850]],
                      data["u_wind"][case_idx, positions[850]],
                      data["v_wind"][case_idx, positions[850]], str(case_day),
                      diag.get("vector_stride", 8))
    if "vertical_velocity" in data:
        save_case_500(figures / "04_case_500hpa.png", lon, lat,
                      data["geopotential"][case_idx, positions[500]],
                      data["vertical_velocity"][case_idx, positions[500]], str(case_day))
    save_three_levels(figures / "05_case_three_levels.png", lon, lat, data,
                      positions, case_idx, str(case_day), diag.get("vector_stride", 8))

    max_idx = int(np.nanargmax(precip))
    periods = [{"start": str(daily_days[g[0]]), "end": str(daily_days[g[-1]]),
                "days": len(g), "peak_mm": round(float(np.nanmax(precip[g])), 2)} for g in events]
    summary = {
        "case": cfg["case"]["name"], "start": str(start), "end": str(end),
        "case_date": str(case_day), "case_precip_mm": round(float(precip[case_idx]), 2),
        "precipitation": {"total_mm": round(float(np.nansum(precip)), 2),
                          "mean_daily_mm": round(float(np.nanmean(precip)), 2),
                          "max_daily_mm": round(float(precip[max_idx]), 2),
                          "max_date": str(daily_days[max_idx])},
        "events": {"active_threshold_mm": round(active_threshold, 2),
                   "weak_threshold_mm": round(weak_threshold, 2),
                   "active_day_count": int(len(active)), "weak_day_count": int(len(weak)),
                   "periods": periods},
        "missing_diagnostics": missing,
        "notes": ["Percentile classes describe this case window, not climatological anomalies.",
                  "Review every generated figure before accepting the automatic case date."],
    }
    (output / "analysis_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with (output / "event_catalog.csv").open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.writer(handle)
        writer.writerow(["date", "precip_mm", "active_day", "weak_day"])
        for i, day in enumerate(daily_days):
            writer.writerow([day, f"{precip[i]:.3f}", int(i in set(active)), int(i in set(weak))])
    template = Path(__file__).resolve().parents[1] / "assets" / "report-template.md"
    render_report(template, output / "report.draft.md", cfg, summary)
    print(json.dumps({"output": str(output), "summary": summary}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
