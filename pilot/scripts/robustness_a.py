"""Robustness checks for Test A: did index-option prices capitalise the exercise STT?

  python -I pilot\\scripts\\robustness_a.py        (run from the project folder)

Reads pilot/out/panel_a/*.csv and writes tables to pilot/out/robustness/.
Standard library only: the panel derives from downloaded files, so the script
is meant to run in isolated mode. Measurement logic is reused from test_a.py.
"""
from __future__ import annotations

import csv
import datetime as dt
import math
import pathlib
import random
import statistics
import sys
from typing import Callable, Iterable, NamedTuple, Sequence, TypeVar

HERE = pathlib.Path(__file__).resolve().parent
sys.dont_write_bytecode = True      # importing test_a must not create files beside it
sys.path.insert(0, str(HERE))       # isolated mode leaves the script folder off the path
import test_a as base  # noqa: E402

PANEL_DIR = HERE.parent / "out" / "panel_a"
OUT_DIR = HERE.parent / "out" / "robustness"
BASELINE_CSV = HERE.parent / "out" / "test_a_full.csv"

T = TypeVar("T")
Legs = list[tuple[float, float]]    # (strike, price) of the options on one side of a box
Band = tuple[tuple[float | None, float | None], tuple[float | None, float | None]]
Triple = tuple[str, float, float]   # symbol, two tax charges in points, box discount in points

BOX, GAP = "box_share", "oi_log_gap"
DIRECTION = {BOX: 1.0, GAP: -1.0}   # predicted sign of the pre-minus-post difference
BOTH_KINDS = ("CE", "PE")
MAIN_BAND: Band = base.BANDS["main"]
DEPTH_BANDS: dict[str, Band] = {
    "1-2 tax charges": ((1.0, None), (2.0, None)),
    "2-3 tax charges": ((2.0, None), (3.0, None)),
    "3-5 tax charges": ((3.0, None), (5.0, None)),
    "5-8 tax charges": ((5.0, None), (8.0, None)),
    "2.5-5% of index": ((None, 0.025), (None, 0.05)),
}
VOLUME_THRESHOLDS = (50, 100, 500, 2000)
PLACEBO_WINDOWS = (10, 20, 30, 40)
NARROW_WINDOWS = (8, 12, 26)
CRISIS = (dt.date(2020, 3, 1), dt.date(2020, 6, 30))
BLOCK_LENGTH = 4
RESAMPLES = 2000
SEED = 20190901
NEWEY_WEST_LAGS = 4
MAX_PRIOR_GAP_DAYS = 4              # calendar days; a longer gap means the previous trading day is
                                    # not in the panel, so the expiry gets no open-interest values
SIGNIFICANCE = 0.05
NORMAL_CRITICAL = 1.96
SAVED_ROUNDING = 0.0001             # test_a_full.csv stores four decimals
RERUN_NOTE = (
    "**Note, 2026-11-25: open-interest checks re-run on the corrected panel.** For four index-expiries "
    "around Diwali (BANKNIFTY 2017-10-18 and 2018-11-06, BANKNIFTY and NIFTY 2021-11-03) the panel lacked "
    "the trading day before expiry, so the open-interest measure compared the expiry close with a chain "
    "5 or 6 calendar days older. The three missing days (2017-10-17, 2018-11-05, 2021-11-02) are now in "
    f"the panel, and an expiry whose nearest earlier panel day is more than {MAX_PRIOR_GAP_DAYS} calendar "
    "days before it now gets no open-interest values. The open-interest figures below replace the earlier "
    "ones. The box discount at the expiry close does not use the day before, so the box figures are "
    "unchanged except check 9, whose day-before comparison now covers all 437 index-expiries instead of 433 "
    "(check 6a's index-move cutoff moved from 1.9400% to 1.9373% and drops the same 43 index-expiries).")


class Obs(NamedTuple):
    """One index-expiry: the expiry-day chain and the previous trading day's."""
    symbol: str
    expiry: dt.date
    spot: float
    monthly: bool
    today: base.Chain
    prior: base.Chain
    prior_spot: float
    prior_gap: int                  # calendar days back to the prior chain, 0 if there is none

    @property
    def pre(self) -> bool:
        return self.expiry < base.TAX_CHANGE

    @property
    def adjacent(self) -> bool:
        """The prior chain is from the trading day immediately before expiry."""
        return 0 < self.prior_gap <= MAX_PRIOR_GAP_DAYS

    @property
    def key(self) -> tuple[str, dt.date]:
        return self.symbol, self.expiry


Measure = Callable[[Obs], float]
Point = tuple[Obs, float]


# ---------------------------------------------------------------------- load

def load_observations(panel_dir: pathlib.Path) -> list[Obs]:
    panel = base.load_panel(panel_dir)
    found = []
    for (symbol, expiry), entry in sorted(panel.items(), key=lambda item: (item[0][1], item[0][0])):
        today = entry["days"].get(expiry)
        if not today:
            continue
        monthly = entry["settle"] > 0
        spot = entry["settle"] if monthly else base.implied_spot(today)
        if not spot > 0:
            continue
        earlier = [day for day in entry["days"] if day < expiry]
        prior = entry["days"][max(earlier)] if earlier else {}
        gap = (expiry - max(earlier)).days if earlier else 0
        found.append(Obs(symbol, expiry, spot, monthly, today, prior, base.implied_spot(prior), gap))
    return found


# ------------------------------------------------------------------ measures

def legs(chain: base.Chain, spot: float, band: Band, min_contracts: int) -> tuple[Legs, Legs]:
    """(strike, close) of the in-the-money calls and puts inside the depth band."""
    low, high = base.band_limits(band, spot)
    calls, puts = [], []
    for (strike, kind), (close, volume, _) in chain.items():
        if low <= base.depth(strike, kind, spot) <= high and volume >= min_contracts and close > 0:
            (calls if kind == "CE" else puts).append((strike, close))
    return calls, puts


def box_from(calls: Legs, puts: Legs) -> float:
    """Payoff minus cost, in index points, of the average call and put combined."""
    if not calls or not puts:
        return math.nan
    mean = statistics.fmean
    return (mean(k for k, _ in puts) - mean(k for k, _ in calls)
            - mean(c for _, c in calls) - mean(p for _, p in puts))


def box_points(chain: base.Chain, spot: float, band: Band, min_contracts: int) -> float:
    return box_from(*legs(chain, spot, band, min_contracts))


def net_of_opposite(chain: base.Chain, chosen: Legs, kind: str) -> Legs:
    """Subtract the out-of-the-money option at the same strike, which removes time value."""
    other = "PE" if kind == "CE" else "CE"
    netted = []
    for strike, close in chosen:
        price, volume, _ = chain.get((strike, other), (math.nan, 0.0, 0.0))
        if volume >= base.MIN_CONTRACTS and price > 0:
            netted.append((strike, close - price))
    return netted


def four_leg_points(chain: base.Chain, spot: float) -> float:
    calls, puts = legs(chain, spot, MAIN_BAND, base.MIN_CONTRACTS)
    return box_from(net_of_opposite(chain, calls, "CE"), net_of_opposite(chain, puts, "PE"))


def box_share(band: Band, min_contracts: int) -> Measure:
    def measure(obs: Obs) -> float:
        return box_points(obs.today, obs.spot, band, min_contracts) / (2 * base.OLD_RATE * obs.spot)
    return measure


def main_box_points(obs: Obs) -> float:
    return box_points(obs.today, obs.spot, MAIN_BAND, base.MIN_CONTRACTS)


def day_box_share(day_before: bool, four_leg: bool) -> Measure:
    """Main-band box share on the expiry day or the trading day before, by that day's spot."""
    def measure(obs: Obs) -> float:
        chain, spot = (obs.prior, obs.prior_spot) if day_before else (obs.today, obs.spot)
        if (day_before and not obs.adjacent) or not spot > 0:
            return math.nan
        points = (four_leg_points(chain, spot) if four_leg
                  else box_points(chain, spot, MAIN_BAND, base.MIN_CONTRACTS))
        return points / (2 * base.OLD_RATE * spot)
    return measure


def leg_share(kind: str) -> Measure:
    """Mean intrinsic value minus close of one leg, in units of one old tax charge."""
    def measure(obs: Obs) -> float:
        calls, puts = legs(obs.today, obs.spot, MAIN_BAND, base.MIN_CONTRACTS)
        chosen = calls if kind == "CE" else puts
        if not chosen:
            return math.nan
        gaps = [base.depth(strike, kind, obs.spot) - close for strike, close in chosen]
        return statistics.fmean(gaps) / (base.OLD_RATE * obs.spot)
    return measure


def retention(obs: Obs, band: Band, in_the_money: bool, kinds: Sequence[str]) -> float:
    """Open interest left at the expiry close as a share of the previous trading day's.

    Undefined when the nearest earlier panel day is more than MAX_PRIOR_GAP_DAYS back:
    that chain is not the previous trading day's (same guard as the main result).
    """
    if not obs.adjacent:
        return math.nan
    low, high = base.band_limits(band, obs.spot)
    now = before = 0.0
    for (strike, kind), (_, _, interest) in obs.today.items():
        signed = base.depth(strike, kind, obs.spot)
        if kind in kinds and low <= (signed if in_the_money else -signed) <= high:
            previous = obs.prior.get((strike, kind), (0.0, 0.0, 0.0))[2]
            if previous > 0:
                now, before = now + interest, before + previous
    return now / before if before > 0 else math.nan


def oi_retention(in_the_money: bool) -> Measure:
    def measure(obs: Obs) -> float:
        return retention(obs, base.OI_BAND, in_the_money, BOTH_KINDS)
    return measure


def oi_gap(band: Band, kinds: Sequence[str]) -> Measure:
    def measure(obs: Obs) -> float:
        inside = retention(obs, band, True, kinds)
        outside = retention(obs, band, False, kinds)
        return math.log(inside / outside) if inside > 0 and outside > 0 else math.nan
    return measure


def move(obs: Obs) -> float:
    """Absolute log change of the index level from the previous trading day."""
    known = obs.adjacent and obs.prior_spot > 0
    return abs(math.log(obs.spot / obs.prior_spot)) if known else math.nan


def evaluate(sample: Iterable[Obs], measure: Measure) -> list[Point]:
    return [(obs, value) for obs in sample if math.isfinite(value := measure(obs))]


# ---------------------------------------------------------------- statistics

def split(points: Sequence[Point]) -> tuple[list[float], list[float]]:
    return [v for obs, v in points if obs.pre], [v for obs, v in points if not obs.pre]


def dated(points: Sequence[Point]) -> list[tuple[dt.date, float]]:
    """One value per expiry date: the mean across indices expiring that day."""
    grouped: dict[dt.date, list[float]] = {}
    for obs, value in points:
        grouped.setdefault(obs.expiry, []).append(value)
    return [(day, statistics.fmean(found)) for day, found in sorted(grouped.items())]


def block_resample(series: Sequence[T], rng: random.Random, block: int) -> list[T]:
    drawn: list[T] = []
    while len(drawn) < len(series):
        start = rng.randrange(max(1, len(series) - block + 1))
        drawn.extend(series[start:start + block])
    return drawn[:len(series)]


def interval(draws: Sequence[float]) -> tuple[float, float]:
    cuts = statistics.quantiles(draws, n=40)
    return cuts[0], cuts[-1]


def difference_interval(pre: Sequence[float], post: Sequence[float], rng: random.Random) -> tuple[float, float]:
    mean = statistics.fmean
    return interval([mean(block_resample(pre, rng, BLOCK_LENGTH)) - mean(block_resample(post, rng, BLOCK_LENGTH))
                     for _ in range(RESAMPLES)])


def newey_west(series: Sequence[tuple[dt.date, float]], lags: int) -> tuple[float, float]:
    """Pre-minus-post difference in means and its Bartlett-kernel HAC standard error."""
    pre = [v for day, v in series if day < base.TAX_CHANGE]
    post = [v for day, v in series if day >= base.TAX_CHANGE]
    mean_pre, mean_post = statistics.fmean(pre), statistics.fmean(post)
    influence = [(v - mean_pre) / len(pre) if day < base.TAX_CHANGE else -(v - mean_post) / len(post)
                 for day, v in series]
    variance = sum(z * z for z in influence)
    for lag in range(1, lags + 1):
        weight = 1 - lag / (lags + 1)
        variance += 2 * weight * sum(influence[t] * influence[t - lag] for t in range(lag, len(influence)))
    return mean_pre - mean_post, math.sqrt(variance)


def pooled_slope(triples: Sequence[Triple]) -> float:
    return base.slope([x for _, x, _ in triples], [y for _, _, y in triples])[0]


def within_slope(triples: Sequence[Triple]) -> float:
    centred: list[Triple] = []
    for symbol in base.SYMBOLS:
        group = [(x, y) for name, x, y in triples if name == symbol]
        if group:
            mean_x, mean_y = statistics.fmean(x for x, _ in group), statistics.fmean(y for _, y in group)
            centred += [(symbol, x - mean_x, y - mean_y) for x, y in group]
    return pooled_slope(centred)


def symbol_ratio(triples: Sequence[Triple], column: int) -> float:
    """Bank Nifty mean over Nifty mean of the tax (column 1) or the discount (column 2)."""
    means = [statistics.fmean(t[column] for t in triples if t[0] == symbol) for symbol in base.SYMBOLS]
    return means[0] / means[1]


def discount_ratio(triples: Sequence[Triple]) -> float:
    return symbol_ratio(triples, 2)


def date_bootstrap(data: dict[dt.date, list[Triple]], statistic: Callable[[Sequence[Triple]], float],
                   rng: random.Random) -> tuple[float, float]:
    days = sorted(data)
    draws = []
    for _ in range(RESAMPLES):
        draws.append(statistic([t for day in block_resample(days, rng, BLOCK_LENGTH) for t in data[day]]))
    return interval(draws)


# ---------------------------------------------------------------- table rows

def summary_row(check: str, outcome: str, variant: str, pre: Sequence[float], post: Sequence[float]) -> dict:
    row: dict = {"check": check, "outcome": outcome, "variant": variant}
    for label, sample in (("pre", pre), ("post", post)):
        row[f"n_{label}"] = len(sample)
        row[f"mean_{label}"] = statistics.fmean(sample) if sample else math.nan
        row[f"median_{label}"] = statistics.median(sample) if sample else math.nan
        row[f"positive_{label}"] = sum(v > 0 for v in sample) / len(sample) if sample else math.nan
    return row


def prepost_row(check: str, outcome: str, variant: str, points: Sequence[Point]) -> dict:
    return summary_row(check, outcome, variant, *split(points))


def baseline_rows(sample: Sequence[Obs], baseline: dict[str, list[Point]]) -> list[dict]:
    return [prepost_row("00_baseline", BOX, "box discount / two tax charges", baseline[BOX]),
            prepost_row("00_baseline", GAP, "in-the-money retention", evaluate(sample, oi_retention(True))),
            prepost_row("00_baseline", GAP, "out-of-the-money retention", evaluate(sample, oi_retention(False))),
            prepost_row("00_baseline", GAP, "log gap, in minus out of the money", baseline[GAP])]


def volume_rows(sample: Sequence[Obs]) -> list[dict]:
    rows = []
    for threshold in VOLUME_THRESHOLDS:
        note = " (baseline)" if threshold == base.MIN_CONTRACTS else ""
        rows.append(prepost_row("01_volume", BOX, f"each leg >= {threshold} contracts{note}",
                                evaluate(sample, box_share(MAIN_BAND, threshold))))
    return rows


def band_rows(sample: Sequence[Obs]) -> list[dict]:
    rows = [prepost_row("02_depth", BOX, name, evaluate(sample, box_share(band, base.MIN_CONTRACTS)))
            for name, band in DEPTH_BANDS.items()]
    return rows + [prepost_row("02_depth", GAP, name, evaluate(sample, oi_gap(band, BOTH_KINDS)))
                   for name, band in DEPTH_BANDS.items()]


def leg_rows(sample: Sequence[Obs]) -> list[dict]:
    monthly = [obs for obs in sample if obs.monthly]
    rows = [prepost_row("08_legs", BOX, f"{name} only / one tax charge (monthly, exact settlement)",
                        evaluate(monthly, leg_share(kind))) for name, kind in (("calls", "CE"), ("puts", "PE"))]
    rows.append(prepost_row("08_legs", BOX, "box / two tax charges (monthly, exact settlement)",
                            evaluate(monthly, box_share(MAIN_BAND, base.MIN_CONTRACTS))))
    return rows + [prepost_row("08_kinds", GAP, f"{name} only", evaluate(sample, oi_gap(base.OI_BAND, (kind,))))
                   for name, kind in (("calls", "CE"), ("puts", "PE"))]


def prior_day_rows(sample: Sequence[Obs]) -> list[dict]:
    """Check 9 on index-expiries where all four versions of the statistic exist."""
    variants = (("day before: four-leg box (time value netted out)", True, True),
                ("expiry day: four-leg box", False, True),
                ("day before: in-the-money call + put only (includes time value)", True, False),
                ("expiry day: in-the-money call + put only (baseline statistic)", False, False))
    measured = [(name, evaluate(sample, day_box_share(before, four))) for name, before, four in variants]
    paired = set.intersection(*[{obs.key for obs, _ in points} for _, points in measured])
    return [prepost_row("09_prior_day", BOX, name, [p for p in points if p[0].key in paired])
            for name, points in measured]


def subset_rows(outcome: str, points: Sequence[Point], cutoff: float) -> list[dict]:
    """Checks 3, 5 and 6: by index, by expiry type, and without turbulent expiries."""
    rows = [prepost_row("03_index", outcome, symbol, [p for p in points if p[0].symbol == symbol])
            for symbol in base.SYMBOLS]
    for name, flag in (("monthly (expiring future in panel)", True), ("weekly only", False)):
        rows.append(prepost_row("05_frequency", outcome, name, [p for p in points if p[0].monthly == flag]))
    dropped = split([p for p in points if move(p[0]) > cutoff])
    label = (f"drop top decile of index move (> {cutoff:.2%}; "
             f"{len(dropped[0])} pre, {len(dropped[1])} post dropped)")
    rows.append(prepost_row("06_calm", outcome, "all index-expiries (baseline)", points))
    rows.append(prepost_row("06_calm", outcome, label, [p for p in points if not move(p[0]) > cutoff]))
    rows.append(prepost_row("06_calm", outcome, "drop Mar-Jun 2020",
                            [p for p in points if not CRISIS[0] <= p[0].expiry <= CRISIS[1]]))
    return rows


def narrow_rows(outcome: str, points: Sequence[Point]) -> list[dict]:
    series = dated(points)
    cut = sum(day < base.TAX_CHANGE for day, _ in series)
    rows = []
    for size in NARROW_WINDOWS:
        before, after = series[max(0, cut - size):cut], series[cut:cut + size]
        label = f"last {size} / first {size} expiry dates ({before[0][0]} to {after[-1][0]})"
        rows.append(summary_row("07_narrow", outcome, label, [v for _, v in before], [v for _, v in after]))
    return rows


def placebo_row(check: str, outcome: str, name: str, points: Sequence[Point], window: int) -> dict:
    series = dated(points)
    result = base.placebo_test(series, base.TAX_CHANGE, window)
    row = {"check": check, "outcome": outcome, "series": name, "window": window, "n_dates": len(series),
           "largest_placebo_date": result.get("largest_placebo_date", "")}
    for field in ("actual", "largest_placebo", "p_value"):
        row[field] = result.get(field, math.nan)
    row["n_placebos"] = result.get("n_placebos", 0)
    row["rank"] = round(result["p_value"] * (1 + result["n_placebos"])) if result else 0
    return row


def distribution_rows(outcome: str, points: Sequence[Point]) -> list[dict]:
    post = [(obs.expiry, v) for obs, v in points if not obs.pre]
    groups = (("post-change, all", [v for _, v in post]),
              ("post-change, excluding Mar-Jun 2020", [v for day, v in post if not CRISIS[0] <= day <= CRISIS[1]]),
              ("Mar-Jun 2020 only", [v for day, v in post if CRISIS[0] <= day <= CRISIS[1]]))
    rows = []
    for name, sample in groups:
        if len(sample) < 2:
            continue
        deciles = statistics.quantiles(sample, n=10)
        rows.append({"check": "06_calm", "outcome": outcome, "sample": name, "n": len(sample),
                     "mean": statistics.fmean(sample), "sd": statistics.stdev(sample), "min": min(sample),
                     "p10": deciles[0], "median": statistics.median(sample), "p90": deciles[-1],
                     "max": max(sample), "positive": sum(v > 0 for v in sample) / len(sample)})
    return rows


def inference_row(outcome: str, points: Sequence[Point], rng: random.Random) -> dict:
    series = dated(points)
    pre = [v for day, v in series if day < base.TAX_CHANGE]
    post = [v for day, v in series if day >= base.TAX_CHANGE]
    low, high = difference_interval(pre, post, rng)
    difference, error = newey_west(series, NEWEY_WEST_LAGS)
    return {"check": "10_inference", "outcome": outcome, "n_pre": len(pre), "n_post": len(post),
            "difference": difference, "boot_low": low, "boot_high": high, "nw_se": error,
            "nw_t": difference / error, "welch_t": base.welch_t(pre, post)}


def dose_row(name: str, triples: Sequence[Triple], estimate: float, bounds: tuple[float, float],
             benchmark: float) -> dict:
    return {"check": "11_dose", "outcome": BOX, "statistic": name, "n": len(triples), "estimate": estimate,
            "boot_low": bounds[0], "boot_high": bounds[1], "benchmark": benchmark}


def dose_rows(points: Sequence[Point], rng: random.Random) -> list[dict]:
    data: dict[dt.date, list[Triple]] = {}
    for obs, box in points:
        if obs.pre:
            data.setdefault(obs.expiry, []).append((obs.symbol, 2 * base.OLD_RATE * obs.spot, box))
    common = {day: found for day, found in data.items() if len(found) == len(base.SYMBOLS)}
    everything = [t for day in sorted(data) for t in data[day]]
    shared = [t for day in sorted(common) for t in common[day]]
    share = statistics.fmean(y for _, _, y in everything) / statistics.fmean(x for _, x, _ in everything)
    unknown = (math.nan, math.nan)
    return [dose_row("slope, pooled (benchmark: mean box / mean tax)", everything, pooled_slope(everything),
                     date_bootstrap(data, pooled_slope, rng), share),
            dose_row("slope, index fixed effects (same benchmark)", everything, within_slope(everything),
                     date_bootstrap(data, within_slope, rng), share),
            dose_row("Bank Nifty / Nifty mean discount, all pre (benchmark: tax ratio)", everything,
                     discount_ratio(everything), unknown, symbol_ratio(everything, 1)),
            dose_row("Bank Nifty / Nifty mean discount, common dates (benchmark: tax ratio)", shared,
                     discount_ratio(shared), date_bootstrap(common, discount_ratio, rng), symbol_ratio(shared, 1))]


def build_tables(sample: Sequence[Obs]) -> dict[str, list[dict]]:
    rng = random.Random(SEED)
    cutoff = statistics.quantiles([m for obs in sample if math.isfinite(m := move(obs))], n=10)[-1]
    baseline = {BOX: evaluate(sample, box_share(MAIN_BAND, base.MIN_CONTRACTS)),
                GAP: evaluate(sample, oi_gap(base.OI_BAND, BOTH_KINDS))}
    tables: dict[str, list[dict]] = {
        "prepost": (baseline_rows(sample, baseline) + volume_rows(sample) + band_rows(sample)
                    + leg_rows(sample) + prior_day_rows(sample)),
        "placebo": [], "distribution": [], "inference": [],
        "dose": dose_rows(evaluate(sample, main_box_points), rng)}
    for outcome, points in baseline.items():
        tables["prepost"] += subset_rows(outcome, points, cutoff) + narrow_rows(outcome, points)
        for symbol in base.SYMBOLS:
            chosen = [p for p in points if p[0].symbol == symbol]
            tables["placebo"].append(placebo_row("03_index", outcome, symbol, chosen, base.PLACEBO_WINDOW))
        tables["placebo"] += [placebo_row("04_windows", outcome, "both indices", points, window)
                              for window in PLACEBO_WINDOWS]
        tables["distribution"] += distribution_rows(outcome, points)
        tables["inference"].append(inference_row(outcome, points, rng))
    return tables


# -------------------------------------------------------------------- report

def cell(value: object) -> str:
    if isinstance(value, float):
        return "n/a" if math.isnan(value) else f"{value:.3f}"
    return str(value)


def span(rows: Sequence[dict], field: str) -> str:
    found = [row[field] for row in rows if not math.isnan(row[field])]
    if not found:
        return "n/a"
    return cell(found[0]) if len(found) == 1 else f"{min(found):.3f} to {max(found):.3f}"


def agrees(row: dict, statistic: str) -> bool:
    return DIRECTION[row["outcome"]] * (row[f"{statistic}_pre"] - row[f"{statistic}_post"]) > 0


def prepost_sentence(rows: Sequence[dict], outcome: str) -> str:
    usable = [row for row in rows if row["n_pre"] and row["n_post"]]
    side = "above" if DIRECTION[outcome] > 0 else "below"
    return (f"Pre-change means are {span(usable, 'mean_pre')} (medians {span(usable, 'median_pre')}) and "
            f"post-change means {span(usable, 'mean_post')} (medians {span(usable, 'median_post')}); pre is "
            f"{side} post, as predicted, in mean in {sum(agrees(r, 'mean') for r in usable)} and in median in "
            f"{sum(agrees(r, 'median') for r in usable)} of {len(usable)} rows with data on both sides.")


def listing_sentence(rows: Sequence[dict], outcome: str) -> str:
    parts = [f"{row['variant']}: mean {row['mean_pre']:.3f} before (median {row['median_pre']:.3f}, "
             f"n = {row['n_pre']}) and {row['mean_post']:.3f} after (median {row['median_post']:.3f}, "
             f"n = {row['n_post']})" for row in rows]
    return "Before and after the change - " + "; ".join(parts) + "."


def anticipation_sentence(rows: Sequence[dict], outcome: str) -> str:
    before, expiry, raw, _ = rows
    return (f"One trading day before expiry the four-leg box sold below its payoff by {before['mean_pre']:.3f} "
            f"of two tax charges on average before the change (median {before['median_pre']:.3f}, positive on "
            f"{before['positive_pre']:.0%} of {before['n_pre']}) and by {before['mean_post']:.3f} after (median "
            f"{before['median_post']:.3f}, n = {before['n_post']}), against {expiry['mean_pre']:.3f} and "
            f"{expiry['mean_post']:.3f} at the expiry close on the same index-expiries; the two-leg statistic "
            f"(mean {raw['mean_pre']:.3f} before, {raw['mean_post']:.3f} after) is dominated by time value on "
            "that day and is not a discount measure.")


def placebo_sentence(rows: Sequence[dict], outcome: str) -> str:
    done = [row for row in rows if row["n_placebos"]]
    if not done:
        return "No row has enough expiry dates on both sides of the change for this test."
    worst = max(done, key=lambda row: row["p_value"])
    return (f"The real date has the largest absolute shift in {sum(row['rank'] == 1 for row in done)} of "
            f"{len(done)} computable rows ({len(rows) - len(done)} not computable); the weakest is "
            f"{worst['series']} at window {worst['window']}, rank {worst['rank']} of {worst['n_placebos'] + 1} "
            f"(p = {worst['p_value']:.4f}).")


def distribution_sentence(rows: Sequence[dict], outcome: str) -> str:
    parts = [f"{row['sample']}: mean {row['mean']:.3f}, median {row['median']:.3f}, n = {row['n']}" for row in rows]
    return "Post-change distribution by sub-period - " + "; ".join(parts) + "."


def inference_sentence(rows: Sequence[dict], outcome: str) -> str:
    row = rows[0]
    verdict = "includes" if row["boot_low"] <= 0 <= row["boot_high"] else "excludes"
    return (f"The date-level pre-minus-post difference is {row['difference']:+.3f}; its moving-block bootstrap "
            f"95% interval [{row['boot_low']:.3f}, {row['boot_high']:.3f}] {verdict} zero, and the "
            f"{NEWEY_WEST_LAGS}-lag Newey-West t is {row['nw_t']:.1f} against {row['welch_t']:.1f} under independence.")


def dose_sentence(rows: Sequence[dict], outcome: str) -> str:
    pooled, within, _, common = rows
    return (f"Each extra point of tax goes with {pooled['estimate']:.3f} points of discount pooled "
            f"(95% {pooled['boot_low']:.3f} to {pooled['boot_high']:.3f}) and {within['estimate']:.3f} within index "
            f"(95% {within['boot_low']:.3f} to {within['boot_high']:.3f}); on common dates Bank Nifty's mean "
            f"discount is {common['estimate']:.2f} times Nifty's (95% {common['boot_low']:.2f} to "
            f"{common['boot_high']:.2f}) against a tax ratio of {common['benchmark']:.2f}.")


PREPOST_COLUMNS = (("variant", "variant"), ("n_pre", "n pre"), ("mean_pre", "mean pre"),
                   ("median_pre", "median pre"), ("positive_pre", ">0 pre"), ("n_post", "n post"),
                   ("mean_post", "mean post"), ("median_post", "median post"), ("positive_post", ">0 post"))
PLACEBO_COLUMNS = (("series", "series"), ("window", "window"), ("n_dates", "dates"), ("actual", "real shift"),
                   ("largest_placebo", "largest placebo"), ("largest_placebo_date", "on"),
                   ("n_placebos", "placebos"), ("rank", "rank"), ("p_value", "p"))
DISTRIBUTION_COLUMNS = (("sample", "sample"), ("n", "n"), ("mean", "mean"), ("sd", "sd"), ("min", "min"),
                        ("p10", "p10"), ("median", "median"), ("p90", "p90"), ("max", "max"), ("positive", ">0"))
INFERENCE_COLUMNS = (("n_pre", "dates pre"), ("n_post", "dates post"), ("difference", "pre - post"),
                     ("boot_low", "boot 2.5%"), ("boot_high", "boot 97.5%"), ("nw_se", "NW se"),
                     ("nw_t", "NW t"), ("welch_t", "Welch t"))
DOSE_COLUMNS = (("statistic", "statistic"), ("n", "n"), ("estimate", "estimate"), ("boot_low", "boot 2.5%"),
                ("boot_high", "boot 97.5%"), ("benchmark", "benchmark"))
# style -> (table holding the rows, columns to show, sentence written under the table)
STYLES = {"prepost": ("prepost", PREPOST_COLUMNS, prepost_sentence),
          "listing": ("prepost", PREPOST_COLUMNS, listing_sentence),
          "anticipation": ("prepost", PREPOST_COLUMNS, anticipation_sentence),
          "placebo": ("placebo", PLACEBO_COLUMNS, placebo_sentence),
          "distribution": ("distribution", DISTRIBUTION_COLUMNS, distribution_sentence),
          "inference": ("inference", INFERENCE_COLUMNS, inference_sentence),
          "dose": ("dose", DOSE_COLUMNS, dose_sentence)}
LAYOUT = (("00_baseline", "listing", "Baseline, all index-expiries"),
          ("01_volume", "prepost", "Check 1: volume threshold on each leg"),
          ("02_depth", "prepost", "Check 2: leg-depth bands"),
          ("03_index", "prepost", "Check 3a: each index separately"),
          ("03_index", "placebo", f"Check 3b: placebo break dates by index, window {base.PLACEBO_WINDOW}"),
          ("04_windows", "placebo", "Check 4: placebo window length, both indices"),
          ("05_frequency", "prepost", "Check 5: monthly versus weekly-only expiries"),
          ("06_calm", "prepost", "Check 6a: excluding high-movement expiries"),
          ("06_calm", "distribution", "Check 6b: post-change distribution with and without Mar-Jun 2020"),
          ("07_narrow", "prepost", "Check 7: narrow windows around 1 Sep 2019 (date-level)"),
          ("08_legs", "listing", "Check 8: call and put legs separately, against the exact settlement"),
          ("08_kinds", "prepost", "Check 8: calls and puts separately"),
          ("09_prior_day", "anticipation", "Check 9: anticipation, the trading day before expiry"),
          ("10_inference", "inference", "Check 10: inference without independence (date-level)"),
          ("11_dose", "dose", "Check 11: dose, pre-change index-expiries (box points on two-tax points)"))
NOT_COMPUTED = (
    "Check 1 for open interest: the retention measure has no volume filter to vary.",
    "Check 8 for the box on weekly-only expiries: no expiring future, so no exact settlement level.",
    "Check 9 for open interest: needs open interest two trading days before expiry; the panel holds only "
    "the expiry day and the day before.",
    "Check 11 for open interest: the tax gives no points-denominated prediction for retention.")


def table_text(rows: Sequence[dict], columns: Sequence[tuple[str, str]]) -> str:
    lines = ["| " + " | ".join(title for _, title in columns) + " |", "|" + "---|" * len(columns)]
    lines += ["| " + " | ".join(cell(row[field]) for field, _ in columns) + " |" for row in rows]
    return "\n".join(lines)


def outcome_sections(outcome: str, tables: dict[str, list[dict]]) -> list[str]:
    sections = []
    for check, style, title in LAYOUT:
        table, columns, sentence = STYLES[style]
        rows = chosen(tables[table], check, outcome)
        if rows:
            sections.append(f"### {title}\n\n{table_text(rows, columns)}\n\n{sentence(rows, outcome)}\n")
    return sections


def flags(tables: dict[str, list[dict]]) -> list[str]:
    """Rows that go against the prediction or fail a conventional threshold."""
    found = []
    for row in tables["prepost"]:
        if row["check"] == "00_baseline" and "retention" in row["variant"]:
            continue
        name = f"{row['check']} / {row['outcome']} / {row['variant']}"
        if not (row["n_pre"] and row["n_post"]):
            found.append(f"{name}: no data on one side (n pre {row['n_pre']}, n post {row['n_post']}).")
        elif not (agrees(row, "mean") and agrees(row, "median")):
            found.append(f"{name}: pre mean {row['mean_pre']:.3f} vs post {row['mean_post']:.3f}; "
                         f"pre median {row['median_pre']:.3f} vs post {row['median_post']:.3f}.")
    for row in tables["placebo"]:
        if not row["p_value"] <= SIGNIFICANCE:
            found.append(f"{row['check']} / {row['outcome']} / {row['series']} window {row['window']}: "
                         f"placebo p = {cell(row['p_value'])} ({row['n_placebos']} placebo dates).")
    for row in tables["inference"]:
        if row["boot_low"] <= 0 <= row["boot_high"] or abs(row["nw_t"]) < NORMAL_CRITICAL:
            found.append(f"10_inference / {row['outcome']}: interval [{row['boot_low']:.3f}, "
                         f"{row['boot_high']:.3f}], Newey-West t {row['nw_t']:.2f}.")
    return found


def chosen(rows: Sequence[dict], check: str, outcome: str) -> list[dict]:
    return [row for row in rows if row["check"] == check and row["outcome"] == outcome]


def box_qualifications(tables: dict[str, list[dict]]) -> list[str]:
    """Computed statements on where the box result is partial, uneven or imprecise."""
    bands = chosen(tables["prepost"], "02_depth", BOX)
    low, high = min(bands, key=lambda r: r["mean_pre"]), max(bands, key=lambda r: r["mean_pre"])
    overall = chosen(tables["prepost"], "00_baseline", BOX)[0]
    spread = {row["sample"]: row for row in chosen(tables["distribution"], "06_calm", BOX)}
    calls, puts, _ = chosen(tables["prepost"], "08_legs", BOX)
    before, expiry = chosen(tables["prepost"], "09_prior_day", BOX)[:2]
    pooled, within = chosen(tables["dose"], "11_dose", BOX)[:2]
    return [
        f"Capitalisation is partial and differs by depth: the pre-change mean share runs from "
        f"{low['mean_pre']:.3f} ({low['variant']}, n = {low['n_pre']}) to {high['mean_pre']:.3f} "
        f"({high['variant']}, n = {high['n_pre']}); it is {overall['mean_pre']:.3f} in the main band, not 1.",
        f"The post-change share is small but not centred on zero: mean {overall['mean_post']:.3f}, median "
        f"{overall['median_post']:.3f}, positive on {overall['positive_post']:.0%} of {overall['n_post']} "
        f"index-expiries, maximum {spread['post-change, all']['max']:.3f}; within Mar-Jun 2020 the mean is "
        f"{spread['Mar-Jun 2020 only']['mean']:.3f} (n = {spread['Mar-Jun 2020 only']['n']}).",
        f"By leg, the pre-change discount is {calls['mean_pre']:.3f} of one tax charge on calls and "
        f"{puts['mean_pre']:.3f} on puts, positive on {calls['positive_pre']:.0%} and {puts['positive_pre']:.0%} "
        f"of {calls['n_pre']} monthly index-expiries (the box on the same expiries is always positive).",
        f"The day before expiry the pre-change four-leg discount is {before['mean_pre']:.3f} of two tax charges "
        f"against {expiry['mean_pre']:.3f} at the expiry close; after the change it is {before['mean_post']:.3f} "
        f"the day before, so the before/after gap that day is {before['mean_pre'] - before['mean_post']:.3f}.",
        f"The within-index dose slope is {within['estimate']:.3f} with a wide interval ({within['boot_low']:.3f} "
        f"to {within['boot_high']:.3f}); the pooled slope of {pooled['estimate']:.3f} leans on the level "
        f"difference between the two indices."]


def sample_qualifications(sample: Sequence[Obs], tables: dict[str, list[dict]]) -> list[str]:
    """Computed statements on the placebo tests and on thin or irregular parts of the sample."""
    notes = []
    for outcome in (BOX, GAP):
        tested = [row for row in tables["placebo"] if row["outcome"] == outcome and row["n_placebos"]]
        worst = max(tested, key=lambda r: abs(r["largest_placebo"] / r["actual"]))
        notes.append(f"{outcome}: the largest placebo shift reaches {abs(worst['largest_placebo'] / worst['actual']):.0%} "
                     f"of the real shift ({worst['series']}, window {worst['window']}, {worst['largest_placebo_date']}); "
                     f"with {worst['n_placebos']} overlapping placebo dates p cannot fall below "
                     f"{1 / (1 + worst['n_placebos']):.4f}.")
    counts = {symbol: sum(obs.pre and obs.symbol == symbol for obs in sample) for symbol in base.SYMBOLS}
    notes.append("Pre-change index-expiries by index: "
                 + ", ".join(f"{symbol} {count}" for symbol, count in counts.items()) + ".")
    distant = [obs for obs in sample if not obs.adjacent]
    if distant:
        notes.append(f"{len(distant)} index-expiries have no chain from the trading day just before expiry (no "
                     f"earlier panel day, or one more than {MAX_PRIOR_GAP_DAYS} calendar days earlier: "
                     + ", ".join(f"{obs.symbol} {obs.expiry}" for obs in distant)
                     + "); they get no open-interest values, check 9 excludes them, and check 6 keeps them "
                     "for the box because their index move cannot be measured.")
    else:
        gaps = sorted({obs.prior_gap for obs in sample})
        notes.append(f"Every index-expiry has a chain from within {MAX_PRIOR_GAP_DAYS} calendar days before expiry "
                     f"(gaps of {', '.join(str(gap) for gap in gaps)} calendar days), so the prior-day guard on "
                     "the open-interest measure removes none.")
    return notes


def cross_check(points: Sequence[Point], field: str) -> str:
    """Compare recomputed baseline values with the saved output of test_a.py."""
    if not BASELINE_CSV.exists():
        return f"{field}: {BASELINE_CSV.name} not found, not cross-checked."
    with BASELINE_CSV.open(encoding="utf-8") as handle:
        saved = {(row["symbol"], row["date"]): float(row[field]) for row in csv.DictReader(handle) if row[field]}
    mine = {(obs.symbol, obs.expiry.isoformat()): value for obs, value in points}
    shared = sorted(saved.keys() & mine.keys(), key=lambda key: (key[1], key[0]))
    worst = max(abs(saved[key] - mine[key]) for key in shared) if shared else math.nan
    apart = [key for key in shared if abs(saved[key] - mine[key]) > SAVED_ROUNDING]
    listed = f" ({', '.join(f'{symbol} {day}' for symbol, day in apart)})" if apart else ""
    return (f"{field}: {len(shared)} index-expiries are in both this run and {BASELINE_CSV.name}; {len(apart)} "
            f"differ by more than {SAVED_ROUNDING}{listed}, largest absolute difference {worst:.5f}; "
            f"{len(saved.keys() - mine.keys())} only in the saved file, {len(mine.keys() - saved.keys())} only here.")


def render(sample: Sequence[Obs], tables: dict[str, list[dict]]) -> str:
    checks = [cross_check(evaluate(sample, box_share(MAIN_BAND, base.MIN_CONTRACTS)), "share_main"),
              cross_check(evaluate(sample, oi_gap(base.OI_BAND, BOTH_KINDS)), "oi_log_gap")]
    lines = ["# Test A robustness checks", "", RERUN_NOTE, "",
             f"{len(sample)} index-expiries with a usable index level, {sample[0].expiry} to {sample[-1].expiry}; "
             f"{sum(obs.monthly for obs in sample)} have an expiring future (exact settlement). "
             "Box share = box discount / two old tax charges (1.0 = fully capitalised); main band = legs 3 tax "
             "charges to 2.5% of the index in the money, each leg >= 100 contracts. Pre = expiry before "
             "1 Sep 2019. Rows are index-expiries unless marked date-level (mean across indices per expiry date). "
             f"Bootstrap: moving blocks of {BLOCK_LENGTH} expiry dates, {RESAMPLES} resamples, seed {SEED}.", "",
             f"Cross-check against the saved pilot output {BASELINE_CSV.name} (written before the correction "
             "above, so its open-interest values for the affected index-expiries are the old ones):", "",
             *[f"- {text}" for text in checks], "",
             "## Box discount", "", *outcome_sections(BOX, tables),
             "## Check 12: open-interest outcome (log gap, in-the-money minus out-of-the-money retention)", "",
             *outcome_sections(GAP, tables),
             "## Mechanical screen: rows with the wrong sign, an empty side, or missing a 5% threshold", "",
             *([f"- {text}" for text in flags(tables)] or ["- none"]), "",
             "## Qualifications (computed from the tables above)", "",
             *[f"- {text}" for text in box_qualifications(tables) + sample_qualifications(sample, tables)], "",
             "## Not computed", "", *[f"- {text}" for text in NOT_COMPUTED], ""]
    return "\n".join(lines)


def write_csv(path: pathlib.Path, rows: Sequence[dict]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        for row in rows:
            writer.writerow({k: (round(v, 6) if isinstance(v, float) else v) for k, v in row.items()})


def main() -> int:
    sample = load_observations(PANEL_DIR)
    if not sample:
        sys.stderr.write(f"no usable index-expiries found in {PANEL_DIR}\n")
        return 1
    tables = build_tables(sample)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for name, rows in tables.items():
        write_csv(OUT_DIR / f"robustness_a_{name}.csv", rows)
    (OUT_DIR / "robustness_a.md").write_text(render(sample, tables), encoding="utf-8")
    sys.stdout.write(f"{len(sample)} index-expiries; wrote {len(tables) + 1} files to {OUT_DIR}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
