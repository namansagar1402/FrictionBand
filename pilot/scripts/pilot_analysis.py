"""Week-1 pilot for FrictionBand: two model-free statistics from NSE closing data.

  python -I pilot_analysis.py box   <raw_old_dir>   <out_dir>
  python -I pilot_analysis.py wedge <raw_udiff_dir> <out_dir> [annual_rate]

box   Test A. Expiry-day box-spread discount around the 1 Sep 2019 change in the
      exercise-STT base. For in-the-money calls (strike K1) and puts (strike K2),
      mean(K2) - mean(K1) - mean(C) - mean(P) is the average discount of a box to
      its payoff. The index level cancels, so no settlement price is needed.
wedge Test B. Daily gap W = F - [K + exp(rT) (C - P)] between the Nifty future
      and the option-implied synthetic forward, around the 1 Apr 2026 futures-STT
      rise, plus futures and options traded quantities.

Standard library only: the inputs are downloaded files, read in isolated mode.
"""
from __future__ import annotations

import csv
import datetime as dt
import io
import math
import pathlib
import statistics
import sys
import zipfile
from typing import Iterable, Iterator

EXERCISE_TAX_CHANGE = dt.date(2019, 9, 1)
FUTURES_TAX_CHANGE = dt.date(2026, 4, 1)
OLD_EXERCISE_RATE = 0.00125  # of settlement value, until 31 Aug 2019

BOX_SYMBOLS = ("BANKNIFTY", "NIFTY")
BOX_MIN_CONTRACTS = 100
BOX_MIN_DEPTH_IN_TAXES = 3.0   # legs in the money by at least 3 old tax charges
BOX_MAX_DEPTH_FRACTION = 0.025  # and by at most 2.5% of the index
IMPLIED_SPOT_STRIKES = 5

WEDGE_SYMBOL = "NIFTY"
WEDGE_MIN_LOTS = 500
WEDGE_STRIKE_BAND = 0.01       # strikes within 1% of the futures close
WEDGE_MIN_STRIKES = 3
WEDGE_MIN_DAYS = 8             # calendar days to expiry
WEDGE_MAX_DAYS = 45
WEDGE_REFERENCE_LEVEL = 25_000.0
DEFAULT_ANNUAL_RATE = 0.055
# Statutory bounds on W at the reference level (ATM, 30 days; see proposal).
BOUNDS = {"pre": (-1.6, 6.7), "post": (-1.9, 14.5)}


def read_zip_rows(path: pathlib.Path) -> Iterator[dict[str, str]]:
    with zipfile.ZipFile(path) as archive:
        with archive.open(archive.namelist()[0]) as handle:
            text = io.TextIOWrapper(handle, encoding="utf-8", errors="replace")
            yield from csv.DictReader(text)


def to_float(text: str) -> float:
    try:
        return float(text)
    except (TypeError, ValueError):
        return math.nan


def quantile(values: list[float], q: float) -> float:
    ordered = sorted(values)
    if not ordered:
        return math.nan
    position = q * (len(ordered) - 1)
    low = math.floor(position)
    high = math.ceil(position)
    return ordered[low] + (ordered[high] - ordered[low]) * (position - low)


def welch_t(first: list[float], second: list[float]) -> float:
    if len(first) < 2 or len(second) < 2:
        return math.nan
    spread = statistics.variance(first) / len(first) + statistics.variance(second) / len(second)
    if spread <= 0:
        return math.nan
    return (statistics.fmean(first) - statistics.fmean(second)) / math.sqrt(spread)


def write_csv(path: pathlib.Path, rows: list[dict]) -> None:
    if not rows:
        return
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


# ---------------------------------------------------------------- Test A: box

def parse_old_date(text: str) -> dt.date:
    return dt.datetime.strptime(text.strip().title(), "%d-%b-%Y").date()


def expiring_chain(rows: Iterable[dict[str, str]], symbol: str, day: dt.date) -> dict:
    """Closing price and volume of each option expiring today, keyed by (strike, type)."""
    chain: dict[tuple[float, str], tuple[float, float]] = {}
    final_settlement = math.nan
    for row in rows:
        if row["SYMBOL"] != symbol or parse_old_date(row["EXPIRY_DT"]) != day:
            continue
        if row["INSTRUMENT"] == "FUTIDX":
            final_settlement = to_float(row["SETTLE_PR"])
        elif row["INSTRUMENT"] == "OPTIDX":
            key = (to_float(row["STRIKE_PR"]), row["OPTION_TYP"])
            chain[key] = (to_float(row["CLOSE"]), to_float(row["CONTRACTS"]))
    return {"chain": chain, "final_settlement": final_settlement}


def implied_spot(chain: dict[tuple[float, str], tuple[float, float]]) -> float:
    """Index level implied by the strikes where traded call and put prices are closest."""
    candidates = []
    for (strike, kind), (call, call_volume) in chain.items():
        if kind != "CE" or call_volume <= 0:
            continue
        put, put_volume = chain.get((strike, "PE"), (math.nan, 0.0))
        if put_volume > 0:
            candidates.append((abs(call - put), strike + call - put))
    nearest = sorted(candidates)[:IMPLIED_SPOT_STRIKES]
    return statistics.median(level for _, level in nearest) if nearest else math.nan


def box_row(day: dt.date, symbol: str, info: dict) -> dict | None:
    chain = info["chain"]
    spot, source = info["final_settlement"], "expiring_future"
    if not spot > 0:
        spot, source = implied_spot(chain), "implied"
    if not spot > 0:
        return None
    old_tax = OLD_EXERCISE_RATE * spot
    low, high = BOX_MIN_DEPTH_IN_TAXES * old_tax, BOX_MAX_DEPTH_FRACTION * spot
    calls, puts = [], []
    for (strike, kind), (close, volume) in chain.items():
        depth = spot - strike if kind == "CE" else strike - spot
        if low <= depth <= high and volume >= BOX_MIN_CONTRACTS and close > 0:
            (calls if kind == "CE" else puts).append((strike, close))
    if not calls or not puts:
        return None
    mean = statistics.fmean
    box = mean(k for k, _ in puts) - mean(k for k, _ in calls) - mean(c for _, c in calls) - mean(p for _, p in puts)
    return {
        "date": day.isoformat(),
        "symbol": symbol,
        "period": "pre" if day < EXERCISE_TAX_CHANGE else "post",
        "spot": round(spot, 2),
        "spot_source": source,
        "old_tax_points": round(old_tax, 2),
        "n_calls": len(calls),
        "n_puts": len(puts),
        "call_discount": round(mean(spot - k - c for k, c in calls), 2),
        "put_discount": round(mean(k - spot - p for k, p in puts), 2),
        "box_discount": round(box, 2),
        "box_over_two_taxes": round(box / (2 * old_tax), 3),
    }


def summarise_box(rows: list[dict]) -> None:
    print("\nTest A: expiry-day box discount, points (positive = box below payoff)")
    print(f"{'symbol':10}{'period':6}{'n':>4}{'mean':>8}{'median':>8}{'share>0':>9}{'mean/2tax':>11}")
    for symbol in BOX_SYMBOLS:
        samples = {}
        for period in ("pre", "post"):
            chosen = [r for r in rows if r["symbol"] == symbol and r["period"] == period]
            values = [r["box_discount"] for r in chosen]
            samples[period] = values
            if not values:
                continue
            share = sum(v > 0 for v in values) / len(values)
            scaled = statistics.fmean(r["box_over_two_taxes"] for r in chosen)
            print(f"{symbol:10}{period:6}{len(values):>4}{statistics.fmean(values):>8.2f}"
                  f"{statistics.median(values):>8.2f}{share:>9.2f}{scaled:>11.3f}")
        print(f"{symbol:10}Welch t (pre minus post) = {welch_t(samples['pre'], samples['post']):.2f}")


def run_box(raw_dir: pathlib.Path, out_dir: pathlib.Path) -> None:
    results = []
    for path in sorted(raw_dir.glob("fo*bhav.csv.zip")):
        rows = list(read_zip_rows(path))
        day = parse_old_date(rows[0]["TIMESTAMP"])
        for symbol in BOX_SYMBOLS:
            row = box_row(day, symbol, expiring_chain(rows, symbol, day))
            if row:
                results.append(row)
    results.sort(key=lambda r: (r["symbol"], r["date"]))
    write_csv(out_dir / "test_a_box.csv", results)
    summarise_box(results)


# -------------------------------------------------------------- Test B: wedge

def nifty_day(rows: Iterable[dict[str, str]]) -> dict:
    futures: dict[dt.date, tuple[float, float]] = {}
    options: dict[tuple[dt.date, float, str], tuple[float, float]] = {}
    futures_units = options_units = futures_open_interest = 0.0
    for row in rows:
        if row["TckrSymb"] != WEDGE_SYMBOL:
            continue
        expiry = dt.date.fromisoformat(row["XpryDt"])
        close, lots = to_float(row["ClsPric"]), to_float(row["TtlTradgVol"])
        units = lots * to_float(row["NewBrdLotQty"])
        if row["OptnTp"] in ("CE", "PE"):
            options[(expiry, to_float(row["StrkPric"]), row["OptnTp"])] = (close, lots)
            options_units += units
        else:
            futures[expiry] = (close, lots)
            futures_units += units
            futures_open_interest += to_float(row["OpnIntrst"])
    return {"futures": futures, "options": options, "futures_units": futures_units,
            "options_units": options_units, "futures_open_interest": futures_open_interest}


def strike_gaps(day: dt.date, expiry: dt.date, future: float, options: dict, rate: float) -> list[float]:
    years = (expiry - day).days / 365
    gaps = []
    for (option_expiry, strike, kind), (call, call_lots) in options.items():
        if option_expiry != expiry or kind != "CE" or abs(strike - future) > WEDGE_STRIKE_BAND * future:
            continue
        put, put_lots = options.get((expiry, strike, "PE"), (math.nan, 0.0))
        if call_lots >= WEDGE_MIN_LOTS and put_lots >= WEDGE_MIN_LOTS:
            gaps.append(future - (strike + math.exp(rate * years) * (call - put)))
    return gaps


def wedge_row(day: dt.date, info: dict, rate: float) -> dict | None:
    eligible = [e for e in sorted(info["futures"]) if WEDGE_MIN_DAYS <= (e - day).days <= WEDGE_MAX_DAYS]
    if not eligible:
        return None
    expiry = eligible[0]
    future = info["futures"][expiry][0]
    gaps = strike_gaps(day, expiry, future, info["options"], rate)
    if len(gaps) < WEDGE_MIN_STRIKES:
        return None
    scale = WEDGE_REFERENCE_LEVEL / future
    return {
        "date": day.isoformat(),
        "period": "pre" if day < FUTURES_TAX_CHANGE else "post",
        "expiry": expiry.isoformat(),
        "days_to_expiry": (expiry - day).days,
        "future": future,
        "n_strikes": len(gaps),
        "gap_median_scaled": round(statistics.median(gaps) * scale, 2),
        "gap_iqr_scaled": round((quantile(gaps, 0.75) - quantile(gaps, 0.25)) * scale, 2),
        "futures_units": info["futures_units"],
        "options_units": info["options_units"],
        "futures_open_interest": info["futures_open_interest"],
    }


def summarise_wedge(rows: list[dict], rate: float) -> None:
    print(f"\nTest B: futures minus synthetic, points at Nifty 25,000 (rate {rate:.3f})")
    print(f"{'period':6}{'n':>4}{'p10':>7}{'p20':>7}{'p50':>7}{'p80':>7}{'p90':>7}{'mean':>7}"
          f"{'noise':>7}{'<low':>6}{'>high':>6}{'fut mn/d':>10}{'fut/opt':>9}")
    samples = {}
    for period in ("pre", "post"):
        chosen = [r for r in rows if r["period"] == period]
        gaps = [r["gap_median_scaled"] for r in chosen]
        samples[period] = gaps
        if not gaps:
            continue
        low, high = BOUNDS[period]
        ratio = sum(r["futures_units"] for r in chosen) / sum(r["options_units"] for r in chosen)
        print(f"{period:6}{len(gaps):>4}" + "".join(f"{quantile(gaps, q):>7.2f}" for q in (0.1, 0.2, 0.5, 0.8, 0.9))
              + f"{statistics.fmean(gaps):>7.2f}{statistics.median(r['gap_iqr_scaled'] for r in chosen):>7.2f}"
              + f"{sum(g < low for g in gaps) / len(gaps):>6.2f}{sum(g > high for g in gaps) / len(gaps):>6.2f}"
              + f"{statistics.fmean(r['futures_units'] for r in chosen) / 1e6:>10.2f}{ratio:>9.5f}")
    if samples.get("pre") and samples.get("post"):
        shift = {q: quantile(samples["post"], q) - quantile(samples["pre"], q) for q in (0.2, 0.5, 0.8)}
        print(f"shift post minus pre: p20 {shift[0.2]:+.2f}, p50 {shift[0.5]:+.2f}, p80 {shift[0.8]:+.2f}; "
              f"one-sided contrast (p80 shift minus p20 shift) {shift[0.8] - shift[0.2]:+.2f}; "
              f"Welch t on means {welch_t(samples['post'], samples['pre']):.2f}")


def run_wedge(raw_dir: pathlib.Path, out_dir: pathlib.Path, rate: float) -> None:
    results = []
    for path in sorted(raw_dir.glob("BhavCopy_NSE_FO_*.zip")):
        rows = list(read_zip_rows(path))
        day = dt.date.fromisoformat(rows[0]["TradDt"])
        row = wedge_row(day, nifty_day(rows), rate)
        if row:
            results.append(row)
    write_csv(out_dir / f"test_b_wedge_r{round(rate * 1000):03d}.csv", results)
    summarise_wedge(results, rate)


def main(argv: list[str]) -> int:
    if len(argv) < 3 or argv[0] not in ("box", "wedge"):
        print(__doc__)
        return 2
    raw_dir, out_dir = pathlib.Path(argv[1]), pathlib.Path(argv[2])
    out_dir.mkdir(parents=True, exist_ok=True)
    if argv[0] == "box":
        run_box(raw_dir, out_dir)
    else:
        run_wedge(raw_dir, out_dir, float(argv[3]) if len(argv) > 3 else DEFAULT_ANNUAL_RATE)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
