"""Write the website's data snapshots from the test results.

The keys, nesting and rounding of ``test_a.json``, ``test_b.json`` and
``meta.json`` are a fixed contract with the website. Only derived statistics
are written; no raw exchange data is redistributed. ``regimes.json`` belongs
to the cost-regime module and is not written here.
"""
from __future__ import annotations

import datetime as dt
import json
import math
from pathlib import Path
from typing import Any

from frictionband.costs import parity_bounds
from frictionband.study.placebo import PlaceboResult
from frictionband.study.test_a import REGIME_CODES, REGIME_LABELS, GroupSummary, TestAResult
from frictionband.study.test_b import PERIOD_POST, PERIOD_PRE, TestBResult, WedgeSummary

TEST_A_FILE = "test_a.json"
TEST_B_FILE = "test_b.json"
META_FILE = "meta.json"
SHARE_DIGITS = 4
POINTS_DIGITS = 2
BOUND_DIGITS = 1
REPRESENTATIVE_PREMIUM = 400.0   # at-the-money call and put, in points, for the statutory bounds
ONE_DAY = dt.timedelta(days=1)
SHIFT_QUANTILES = ("p20", "p50", "p80")
SOURCE = "National Stock Exchange of India Ltd. (www.nseindia.com), daily F&O bhavcopy archive"
NOTICE = ("Educational and research use only. Not investment advice. Derived statistics only; "
          "no raw exchange data is redistributed.")

Json = dict[str, Any]


def rounded(value: float | None, digits: int) -> float | None:
    """Rounded number, or None (JSON null) when it is missing or not finite."""
    if value is None or not math.isfinite(value):
        return None
    return round(value, digits)


def finite_or_none(value: float) -> float | None:
    return value if math.isfinite(value) else None


def difference(after: float | None, before: float | None) -> float | None:
    if after is None or before is None:
        return None
    return round(after - before, POINTS_DIGITS)


def placebo_block(result: PlaceboResult) -> Json:
    return {"actual": rounded(result.actual, SHARE_DIGITS), "p_value": rounded(result.p_value, SHARE_DIGITS),
            "n_placebos": result.n_placebos, "independent_windows": result.independent_windows,
            "largest_placebo": rounded(result.largest_placebo, SHARE_DIGITS),
            "largest_placebo_date": result.largest_placebo_date.isoformat(),
            "shifts": [{"d": item.day.isoformat(), "v": rounded(item.shift, SHARE_DIGITS)}
                       for item in result.shifts]}


def group_block(group: GroupSummary) -> Json:
    return {"regime": group.regime, "regime_label": group.regime_label, "symbol": group.symbol, "n": group.n,
            "mean_share": rounded(group.mean_share, SHARE_DIGITS),
            "median_share": rounded(group.median_share, SHARE_DIGITS),
            "share_positive": rounded(group.share_positive, SHARE_DIGITS),
            "mean_box": rounded(group.mean_box, POINTS_DIGITS),
            "median_box": rounded(group.median_box, POINTS_DIGITS),
            "oi_itm_mean": rounded(group.oi_itm_mean, SHARE_DIGITS),
            "oi_otm_mean": rounded(group.oi_otm_mean, SHARE_DIGITS)}


def headline_block(result: TestAResult) -> Json:
    headline = result.headline
    return {"n_pre": headline.n_pre, "n_post": headline.n_post,
            "mean_share_pre": rounded(headline.mean_share_pre, SHARE_DIGITS),
            "median_share_pre": rounded(headline.median_share_pre, SHARE_DIGITS),
            "mean_share_post": rounded(headline.mean_share_post, SHARE_DIGITS),
            "median_share_post": rounded(headline.median_share_post, SHARE_DIGITS),
            "share_positive_pre": rounded(headline.share_positive_pre, SHARE_DIGITS)}


def build_test_a(result: TestAResult) -> Json:
    box, interest = result.box_share_placebo, result.oi_log_gap_placebo
    if box is None or interest is None:
        raise ValueError("cannot export Test A: the placebo test needs a full window of expiries "
                         "on both sides of the event and at least one clean placebo break")
    expiries = [{"d": row.date.isoformat(), "s": row.symbol, "regime": REGIME_CODES[row.regime],
                 "spot": row.spot, "two_taxes": row.two_taxes, "box": row.box_main, "share": row.share_main,
                 "oi_itm": row.oi_itm, "oi_otm": row.oi_otm} for row in result.rows]
    return {"event": result.event.isoformat(), "opt_out_start": result.opt_out_start.isoformat(),
            "old_rate": result.old_rate, "regime_labels": dict(REGIME_LABELS),
            "headline": headline_block(result),
            "groups": [group_block(group) for group in result.groups],
            "placebo": {"window": result.placebo_window, "box_share": placebo_block(box),
                        "oi_log_gap": placebo_block(interest)},
            "expiries": expiries}


def quantile_block(summary: WedgeSummary) -> Json:
    return {"n": summary.n, "mean": rounded(summary.mean, POINTS_DIGITS),
            "p10": rounded(summary.p10, POINTS_DIGITS), "p20": rounded(summary.p20, POINTS_DIGITS),
            "p50": rounded(summary.p50, POINTS_DIGITS), "p80": rounded(summary.p80, POINTS_DIGITS),
            "p90": rounded(summary.p90, POINTS_DIGITS)}


def bounds_block(result: TestBResult, long_future_exit_taxed: bool) -> Json:
    """Statutory band on the gap on the last day before the event and on the event day.

    Taken from the cost engine for an at-the-money pair at the reference level,
    each option priced at ``REPRESENTATIVE_PREMIUM``.
    """
    level = result.reference_level
    days = {PERIOD_PRE: result.event - ONE_DAY, PERIOD_POST: result.event}
    return {period: [round(limit, BOUND_DIGITS) for limit in parity_bounds(
                day, future=level, strike=level, call=REPRESENTATIVE_PREMIUM, put=REPRESENTATIVE_PREMIUM,
                long_future_exit_taxed=long_future_exit_taxed)]
            for period, day in days.items()}


def whole_if_integral(value: float) -> float | int:
    return int(value) if float(value).is_integer() else value


def build_test_b(result: TestBResult) -> Json:
    if result.pre is None or result.post is None:
        raise ValueError("cannot export Test B: it needs usable trading days on both sides of the event")
    days = [{"d": row.date.isoformat(), "period": row.period, "expiry": row.expiry.isoformat(),
             "dte": row.days_to_expiry, "gap": row.gap_median_scaled, "iqr": row.gap_iqr_scaled,
             "fut_units": finite_or_none(row.futures_units), "opt_units": finite_or_none(row.options_units)}
            for row in result.days]
    pre, post = quantile_block(result.pre), quantile_block(result.post)
    # The shift is taken between the published (rounded) quantiles so the page's numbers add up.
    shift = {name: difference(post[name], pre[name]) for name in SHIFT_QUANTILES}
    return {"event": result.event.isoformat(), "reference_level": whole_if_integral(result.reference_level),
            "annual_rate": result.annual_rate,
            "bounds_long_side_untaxed": bounds_block(result, long_future_exit_taxed=False),
            "bounds_long_side_taxed": bounds_block(result, long_future_exit_taxed=True),
            "quantiles": {"pre": pre, "post": post}, "shift": shift, "days": days}


def build_meta(test_a: TestAResult, test_b: TestBResult, generated: dt.date) -> Json:
    if not test_a.rows or not test_b.days:
        raise ValueError("cannot export: a test produced no observations")
    return {"generated": generated.isoformat(), "source": SOURCE,
            "test_a": {"from": test_a.rows[0].date.isoformat(), "to": test_a.rows[-1].date.isoformat(),
                       "index_expiries": len(test_a.rows)},
            "test_b": {"from": test_b.days[0].date.isoformat(), "to": test_b.days[-1].date.isoformat(),
                       "days": len(test_b.days)},
            "notice": NOTICE}


def write_snapshots(test_a: TestAResult, test_b: TestBResult, out_dir: Path,
                    generated: dt.date | None = None) -> list[Path]:
    """Write test_a.json, test_b.json and meta.json into ``out_dir``; returns their paths.

    Everything is built before anything is written, so an incomplete result
    raises ``ValueError`` and leaves ``out_dir`` untouched. ``generated``
    defaults to today's date.
    """
    payloads = {TEST_A_FILE: build_test_a(test_a), TEST_B_FILE: build_test_b(test_b),
                META_FILE: build_meta(test_a, test_b, generated or dt.date.today())}
    texts = {name: json.dumps(payload, separators=(",", ":"), allow_nan=False)
             for name, payload in payloads.items()}
    out_dir.mkdir(parents=True, exist_ok=True)
    paths: list[Path] = []
    for name, text in texts.items():
        path = out_dir / name
        path.write_text(text, encoding="utf-8")
        paths.append(path)
    return paths
