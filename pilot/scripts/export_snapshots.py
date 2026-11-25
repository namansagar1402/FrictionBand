"""Seed the website's data files from the pilot outputs.

  python export_snapshots.py <pilot_out_dir> <regimes_toml> <web_data_dir>

Writes test_a.json, test_b.json, regimes.json and meta.json. Reads only this
project's own derived CSVs and config, never raw exchange files. The library's
``frictionband.export`` module is expected to reproduce these same shapes.
"""
from __future__ import annotations

import csv
import datetime as dt
import json
import pathlib
import statistics
import sys
import tomllib

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import test_a  # noqa: E402

REGIME_CODES = {"1 taxed, no opt-out": 1, "2 taxed, opt-out": 2, "3 intrinsic": 3}
REGIME_LABELS = {1: "Taxed on contract value, no opt-out", 2: "Taxed on contract value, opt-out available",
                 3: "Taxed on intrinsic value"}
QUANTILES = (0.1, 0.2, 0.5, 0.8, 0.9)


def number(text: str) -> float | None:
    return float(text) if text != "" else None


def quantile(values: list[float], q: float) -> float:
    ordered = sorted(values)
    position = q * (len(ordered) - 1)
    low = int(position)
    high = min(low + 1, len(ordered) - 1)
    return ordered[low] + (ordered[high] - ordered[low]) * (position - low)


def placebo_block(dated: list[tuple[dt.date, float]]) -> dict:
    window = test_a.PLACEBO_WINDOW
    summary = test_a.placebo_test(dated, test_a.TAX_CHANGE, window)
    days = [day for day, _ in dated]
    series = [value for _, value in dated]
    real = next(i for i, day in enumerate(days) if day >= test_a.TAX_CHANGE)
    shifts = [{"d": days[i].isoformat(), "v": round(test_a.break_shift(series, i, window), 4)}
              for i in range(window, len(series) - window + 1)
              if i + window <= real or i - window >= real]
    return {"actual": round(summary["actual"], 4), "p_value": round(summary["p_value"], 4),
            "n_placebos": summary["n_placebos"], "independent_windows": summary["independent_windows"],
            "largest_placebo": round(summary["largest_placebo"], 4),
            "largest_placebo_date": summary["largest_placebo_date"], "shifts": shifts}


def group_summary(rows: list[dict]) -> list[dict]:
    groups = []
    for code in (1, 2, 3):
        for symbol in test_a.SYMBOLS:
            chosen = [r for r in rows if REGIME_CODES[r["regime"]] == code and r["symbol"] == symbol]
            if not chosen:
                continue
            shares = [float(r["share_main"]) for r in chosen]
            boxes = [float(r["box_main"]) for r in chosen]
            itm = [float(r["oi_itm"]) for r in chosen if r["oi_itm"] != ""]
            otm = [float(r["oi_otm"]) for r in chosen if r["oi_otm"] != ""]
            groups.append({
                "regime": code, "regime_label": REGIME_LABELS[code], "symbol": symbol, "n": len(chosen),
                "mean_share": round(statistics.fmean(shares), 4), "median_share": round(statistics.median(shares), 4),
                "share_positive": round(sum(v > 0 for v in shares) / len(shares), 4),
                "mean_box": round(statistics.fmean(boxes), 2), "median_box": round(statistics.median(boxes), 2),
                "oi_itm_mean": round(statistics.fmean(itm), 4) if itm else None,
                "oi_otm_mean": round(statistics.fmean(otm), 4) if otm else None})
    return groups


def build_test_a(rows: list[dict]) -> dict:
    expiries = [{"d": r["date"], "s": r["symbol"], "regime": REGIME_CODES[r["regime"]],
                 "spot": float(r["spot"]), "two_taxes": float(r["two_taxes"]),
                 "box": float(r["box_main"]), "share": float(r["share_main"]),
                 "oi_itm": number(r["oi_itm"]), "oi_otm": number(r["oi_otm"])} for r in rows]
    pre = [float(r["share_main"]) for r in rows if r["period"] == "pre"]
    post = [float(r["share_main"]) for r in rows if r["period"] == "post"]
    return {
        "event": test_a.TAX_CHANGE.isoformat(), "opt_out_start": test_a.OPT_OUT_START.isoformat(),
        "old_rate": test_a.OLD_RATE, "regime_labels": REGIME_LABELS,
        "headline": {"n_pre": len(pre), "n_post": len(post),
                     "mean_share_pre": round(statistics.fmean(pre), 4),
                     "median_share_pre": round(statistics.median(pre), 4),
                     "mean_share_post": round(statistics.fmean(post), 4),
                     "median_share_post": round(statistics.median(post), 4),
                     "share_positive_pre": round(sum(v > 0 for v in pre) / len(pre), 4)},
        "groups": group_summary(rows),
        "placebo": {"window": test_a.PLACEBO_WINDOW,
                    "box_share": placebo_block(test_a.by_date(rows, "share_main")),
                    "oi_log_gap": placebo_block(test_a.by_date(rows, "oi_log_gap"))},
        "expiries": expiries}


def build_test_b(rows: list[dict], rate: float) -> dict:
    days = [{"d": r["date"], "period": r["period"], "expiry": r["expiry"], "dte": int(r["days_to_expiry"]),
             "gap": float(r["gap_median_scaled"]), "iqr": float(r["gap_iqr_scaled"]),
             "fut_units": float(r["futures_units"]), "opt_units": float(r["options_units"])} for r in rows]
    summary = {}
    for period in ("pre", "post"):
        gaps = [d["gap"] for d in days if d["period"] == period]
        summary[period] = {"n": len(gaps), "mean": round(statistics.fmean(gaps), 2),
                           **{f"p{int(q * 100)}": round(quantile(gaps, q), 2) for q in QUANTILES}}
    shift = {key: round(summary["post"][key] - summary["pre"][key], 2) for key in ("p20", "p50", "p80")}
    return {"event": "2026-04-01", "reference_level": 25000, "annual_rate": rate,
            "bounds_long_side_untaxed": {"pre": [-1.6, 6.7], "post": [-1.9, 14.5]},
            "bounds_long_side_taxed": {"pre": [-6.6, 6.7], "post": [-14.4, 14.5]},
            "quantiles": summary, "shift": shift, "days": days}


def jsonable(value):
    if isinstance(value, (dt.date, dt.datetime)):
        return value.isoformat()
    if isinstance(value, dict):
        return {key: jsonable(item) for key, item in value.items()}
    if isinstance(value, list):
        return [jsonable(item) for item in value]
    return value


def read_csv(path: pathlib.Path) -> list[dict]:
    with path.open(encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print(__doc__)
        return 2
    out_dir, regimes_path, web_dir = (pathlib.Path(arg) for arg in argv)
    web_dir.mkdir(parents=True, exist_ok=True)
    rows_a = read_csv(out_dir / "test_a_full.csv")
    rows_b = read_csv(out_dir / "test_b_wedge_r055.csv")
    with regimes_path.open("rb") as handle:
        regimes = jsonable(tomllib.load(handle))
    payloads = {
        "test_a.json": build_test_a(rows_a),
        "test_b.json": build_test_b(rows_b, 0.055),
        "regimes.json": regimes,
        "meta.json": {
            "generated": dt.date.today().isoformat(),
            "source": "National Stock Exchange of India Ltd. (www.nseindia.com), daily F&O bhavcopy archive",
            "test_a": {"from": rows_a[0]["date"], "to": rows_a[-1]["date"], "index_expiries": len(rows_a)},
            "test_b": {"from": rows_b[0]["date"], "to": rows_b[-1]["date"], "days": len(rows_b)},
            "notice": "Educational and research use only. Not investment advice. Derived statistics only; "
                      "no raw exchange data is redistributed."},
    }
    for name, payload in payloads.items():
        (web_dir / name).write_text(json.dumps(payload, separators=(",", ":")), encoding="utf-8")
        print(name, (web_dir / name).stat().st_size, "bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
