#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
figure_digitizer_calibrator.py - Sub-Pixel Axis Calibration, Verification Grid
Overlay & Cochrane Exact Finite-Sample Variance Pooling CLI.

Subcommands:
  grid-overlay : Crop a published figure panel and overlay labeled pixel coordinates
                 for auditable sub-pixel tick & error-bar inspection.
  calibrate    : Convert measured pixel y-coordinates (mean & error-bar tip) into
                 data units via linear least-squares tick calibration, reporting
                 max tick residual and both SD and SEM->SD interpretations.
  pool-groups  : Combine two independent subgroups (e.g., male & female cohorts)
                 using Cochrane Handbook exact finite-sample mean & SD pooling.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path


def cmd_grid_overlay(args: argparse.Namespace) -> None:
    from PIL import Image, ImageDraw
    img_path = Path(args.image)
    if not img_path.exists():
        print(f"[ERROR] Image not found: {img_path}", file=sys.stderr)
        sys.exit(1)

    im = Image.open(img_path).convert("RGB")
    w, h = im.size
    x0 = args.x0 if args.x0 is not None else 0
    y0 = args.y0 if args.y0 is not None else 0
    x1 = args.x1 if args.x1 is not None else w
    y1 = args.y1 if args.y1 is not None else h

    crop = im.crop((x0, y0, x1, y1))
    dr = ImageDraw.Draw(crop)
    cw, ch = crop.size
    for gx in range(0, cw, args.step_x):
        dr.line([(gx, 0), (gx, ch)], fill=(215, 232, 255), width=1)
        dr.text((gx + 2, 2), str(x0 + gx), fill=(0, 75, 190))
    for gy in range(0, ch, args.step_y):
        dr.line([(0, gy), (cw, gy)], fill=(255, 222, 222), width=1)
        dr.text((2, gy + 1), str(y0 + gy), fill=(190, 0, 0))

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    crop.save(out_path)
    print(f"Success! Verification grid overlay written to: {out_path}")


def cmd_calibrate(args: argparse.Namespace) -> None:
    tick_px = [float(x) for x in args.tick_px.split(",")]
    tick_val = [float(x) for x in args.tick_val.split(",")]
    if len(tick_px) != len(tick_val) or len(tick_px) < 2:
        print("[ERROR] --tick-px and --tick-val must have equal length >= 2.", file=sys.stderr)
        sys.exit(1)

    # Ordinary least squares: val = a + b * px
    n_t = len(tick_px)
    mx = sum(tick_px) / n_t
    my = sum(tick_val) / n_t
    sxx = sum((x - mx) ** 2 for x in tick_px)
    sxy = sum((x - mx) * (y - my) for x, y in zip(tick_px, tick_val))
    slope = sxy / sxx
    intercept = my - slope * mx

    residuals = [abs((intercept + slope * x) - y) for x, y in zip(tick_px, tick_val)]
    max_resid = max(residuals)

    mean_val = intercept + slope * args.mean_px
    err_mag = abs((intercept + slope * args.err_px) - mean_val)
    sd_if_sem = err_mag * math.sqrt(args.n)

    payload = {
        "n": args.n,
        "calibration": {
            "intercept": round(intercept, 6),
            "slope_per_px": round(slope, 6),
            "max_tick_residual": round(max_resid, 6),
        },
        "extracted": {
            "mean": round(mean_val, 4),
            "error_bar_magnitude": round(err_mag, 4),
            "sd_if_bar_is_sd": round(err_mag, 4),
            "sd_if_bar_is_sem": round(sd_if_sem, 4),
        },
    }
    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"Success! Calibrated values (max tick residual={max_resid:.5f}) written to: {out_path}")


def cmd_pool_groups(args: argparse.Namespace) -> None:
    """Cochrane Handbook §6.5.2.10 exact finite-sample formula for combining two groups."""
    n1, m1, sd1 = args.n1, args.m1, args.sd1
    n2, m2, sd2 = args.n2, args.m2, args.sd2
    if n1 < 1 or n2 < 1 or (n1 + n2) < 2:
        print("[ERROR] Group sample sizes must be positive with n1 + n2 >= 2.", file=sys.stderr)
        sys.exit(1)

    n_tot = n1 + n2
    m_tot = (n1 * m1 + n2 * m2) / n_tot
    num = (n1 - 1) * (sd1 ** 2) + (n2 - 1) * (sd2 ** 2) + (n1 * n2 / n_tot) * ((m1 - m2) ** 2)
    sd_tot = math.sqrt(num / (n_tot - 1))

    payload = {
        "group_1": {"n": n1, "mean": m1, "sd": sd1},
        "group_2": {"n": n2, "mean": m2, "sd": sd2},
        "pooled": {
            "n_total": n_tot,
            "mean_total": round(m_tot, 4),
            "sd_total": round(sd_tot, 4),
        },
    }
    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"Success! Pooled cohort (N={n_tot}, Mean={m_tot:.4f}, SD={sd_tot:.4f}) written to: {out_path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Sub-pixel figure axis calibrator and Cochrane subgroup variance pooler.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_grid = sub.add_parser("grid-overlay", help="Save cropped figure panel with labeled pixel coordinate grid.")
    p_grid.add_argument("--image", required=True, help="Input PNG/TIFF/JPG figure path.")
    p_grid.add_argument("--output", required=True, help="Output PNG grid-overlay path.")
    p_grid.add_argument("--x0", type=int, default=None)
    p_grid.add_argument("--y0", type=int, default=None)
    p_grid.add_argument("--x1", type=int, default=None)
    p_grid.add_argument("--y1", type=int, default=None)
    p_grid.add_argument("--step-x", type=int, default=50)
    p_grid.add_argument("--step-y", type=int, default=25)
    p_grid.set_defaults(func=cmd_grid_overlay)

    p_cal = sub.add_parser("calibrate", help="Calibrate pixel coordinates against axis ticks and compute Mean/SD.")
    p_cal.add_argument("--tick-px", required=True, help="Comma-separated pixel coordinates of axis ticks.")
    p_cal.add_argument("--tick-val", required=True, help="Comma-separated numerical axis values of those ticks.")
    p_cal.add_argument("--mean-px", type=float, required=True, help="Measured pixel coordinate of point/bar mean.")
    p_cal.add_argument("--err-px", type=float, required=True, help="Measured pixel coordinate of error-bar tip.")
    p_cal.add_argument("--n", type=int, required=True, help="Arm sample size n (for SEM -> SD cross-check).")
    p_cal.add_argument("--output", required=True, help="Output JSON path.")
    p_cal.set_defaults(func=cmd_calibrate)

    p_pool = sub.add_parser("pool-groups", help="Pool two subgroups via exact Cochrane finite-sample variance formula.")
    p_pool.add_argument("--n1", type=int, required=True)
    p_pool.add_argument("--m1", type=float, required=True)
    p_pool.add_argument("--sd1", type=float, required=True)
    p_pool.add_argument("--n2", type=int, required=True)
    p_pool.add_argument("--m2", type=float, required=True)
    p_pool.add_argument("--sd2", type=float, required=True)
    p_pool.add_argument("--output", required=True, help="Output JSON path.")
    p_pool.set_defaults(func=cmd_pool_groups)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
