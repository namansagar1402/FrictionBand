"""Test A: did index option prices capitalise India's exercise STT?

Until 31 Aug 2019 an exercised option paid 0.125% of full contract value; from
1 Sep 2019, 0.125% of intrinsic value. A box (in-the-money call at K1 plus
in-the-money put at K2) pays K2 - K1 at expiry, so before the change it should
close below that payoff by up to two tax charges, and at about zero after. The
same change should show in how much in-the-money open interest is left to be
exercised at the expiry close.

One row is produced per index and expiry, and the break at the tax change is
ranked against placebo breaks at every other clean date.
"""
from __future__ import annotations

import csv
import datetime as dt
import math
import statistics
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import ClassVar

from frictionband.ingest.bhavcopy import KIND_FUTURE, read_quotes, to_float
from frictionband.study.measure import (
    OLD_RATE,
    Band,
    DepthLimit,
    Leg,
    box_discount,
    implied_spot,
    retained_interest,
    welch_t,
)
from frictionband.study.placebo import PlaceboResult, placebo_test

SYMBOLS = ("BANKNIFTY", "NIFTY")
OPT_OUT_START = dt.date(2017, 8, 31)   # "do not exercise" facility begins
TAX_CHANGE = dt.date(2019, 9, 1)       # exercise STT base becomes intrinsic value
MAIN_WINDOW = (dt.date(2019, 3, 1), dt.date(2020, 2, 29))
MAX_DAYS_BEFORE_EXPIRY = 6
MAX_PRIOR_DAY_GAP = 4                  # calendar days from the prior day to expiry: a weekend plus a holiday
PLACEBO_WINDOW = 20                    # expiries on each side of a break
MAIN_BAND = "main"
BANDS: Mapping[str, Band] = {
    MAIN_BAND: Band(DepthLimit(taxes=3.0), DepthLimit(fraction=0.025)),
    "near": Band(DepthLimit(taxes=1.0), DepthLimit(taxes=3.0)),
    "deep": Band(DepthLimit(fraction=0.025), DepthLimit(fraction=0.05)),
}
OI_BAND = Band(DepthLimit(taxes=1.0), DepthLimit(fraction=0.025))
REGIME_NAMES: Mapping[int, str] = {1: "1 taxed, no opt-out", 2: "2 taxed, opt-out", 3: "3 intrinsic"}
REGIME_CODES: Mapping[str, int] = {name: code for code, name in REGIME_NAMES.items()}
REGIME_LABELS: Mapping[int, str] = {1: "Taxed on contract value, no opt-out",
                                    2: "Taxed on contract value, opt-out available",
                                    3: "Taxed on intrinsic value"}
PERIOD_PRE = "pre"
PERIOD_POST = "post"
SOURCE_FUTURE = "expiring_future"
SOURCE_IMPLIED = "implied"
ARCHIVE_GLOB = "*.zip"
EXTRACTION_VERSION = 2                 # raise whenever panel_rows would keep different lines
CACHE_MARK = "#frictionband-panel"     # opens the first line of every cache file
PANEL_FIELDS =("date", "symbol", "expiry", "kind", "strike", "close", "contracts", "open_int")
CSV_FIELDS = ("date", "symbol", "regime", "period", "spot", "spot_source", "two_taxes", "box_main",
              "share_main", "box_near", "share_near", "box_deep", "share_deep", "oi_itm", "oi_otm",
              "oi_log_gap")

ExpiryKey = tuple[str, dt.date]
DayChains = dict[dt.date, dict[tuple[float, str], Leg]]


@dataclass(frozen=True, slots=True)
class PanelRow:
    """What Test A keeps from one bhavcopy line; also one line of the extraction cache."""

    day: dt.date
    symbol: str
    expiry: dt.date
    kind: str
    strike: float
    value: float               # option close; for the expiring future, its final settlement price
    volume: float
    open_interest: float


@dataclass(frozen=True)
class ExpiryPanel:
    settle: float              # final settlement of the expiring future, NaN if absent
    days: Mapping[dt.date, Mapping[tuple[float, str], Leg]]


@dataclass(frozen=True)
class ExpiryRow:
    """One index-expiry; the fields of the pilot's test_a_full.csv."""

    date: dt.date
    symbol: str
    regime: str
    period: str
    spot: float
    spot_source: str
    two_taxes: float
    box_main: float
    share_main: float
    box_near: float | None
    share_near: float | None
    box_deep: float | None
    share_deep: float | None
    oi_itm: float | None
    oi_otm: float | None
    oi_log_gap: float | None

    def csv_row(self) -> dict[str, str | float]:
        values = {name: getattr(self, name) for name in CSV_FIELDS}
        return {name: "" if value is None else value.isoformat() if isinstance(value, dt.date) else value
                for name, value in values.items()}


@dataclass(frozen=True)
class Headline:
    n_pre: int
    n_post: int
    mean_share_pre: float
    median_share_pre: float
    mean_share_post: float
    median_share_post: float
    share_positive_pre: float


@dataclass(frozen=True)
class GroupSummary:
    regime: int
    regime_label: str
    symbol: str
    n: int
    mean_share: float
    median_share: float
    share_positive: float
    mean_box: float
    median_box: float
    oi_itm_mean: float | None
    oi_otm_mean: float | None


@dataclass(frozen=True)
class TestAResult:
    __test__: ClassVar[bool] = False   # not a pytest class, whatever the name suggests

    rows: tuple[ExpiryRow, ...]
    headline: Headline
    groups: tuple[GroupSummary, ...]
    box_share_placebo: PlaceboResult | None      # None: too few expiries around the event
    oi_log_gap_placebo: PlaceboResult | None
    main_window_welch_t: float                   # share, pre minus post, Mar 2019 - Feb 2020
    event: dt.date = TAX_CHANGE
    opt_out_start: dt.date = OPT_OUT_START
    old_rate: float = OLD_RATE
    placebo_window: int = PLACEBO_WINDOW


# ------------------------------------------------------------------- extract

def panel_rows(path: Path) -> list[PanelRow]:
    """Near-expiry index options and the expiring future's settlement, for one day's archive."""
    kept: list[PanelRow] = []
    for quote in read_quotes(path, SYMBOLS):
        gap = (quote.expiry - quote.day).days
        if quote.kind != KIND_FUTURE and 0 <= gap <= MAX_DAYS_BEFORE_EXPIRY:
            kept.append(PanelRow(quote.day, quote.symbol, quote.expiry, quote.kind, quote.strike,
                                 quote.close, quote.volume, quote.open_interest))
        elif quote.kind == KIND_FUTURE and gap == 0:
            kept.append(PanelRow(quote.day, quote.symbol, quote.expiry, KIND_FUTURE, 0.0,
                                 quote.settle, quote.volume, quote.open_interest))
    return kept


def cache_stamp(path: Path) -> list[str]:
    """First line a cache file must carry to stand for ``path`` as it is now.

    It records the archive's size and modification time and everything that
    decides which lines are kept, so a replaced archive or a changed setting
    never matches a cache written before the change.
    """
    status = path.stat()
    return [CACHE_MARK, str(EXTRACTION_VERSION), str(status.st_size), str(status.st_mtime_ns),
            "|".join(SYMBOLS), str(MAX_DAYS_BEFORE_EXPIRY)]


def write_cache(marker: Path, stamp: Sequence[str], rows: Sequence[PanelRow]) -> None:
    temporary = marker.with_name(marker.name + ".tmp")
    with temporary.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(stamp)
        writer.writerow(PANEL_FIELDS)
        writer.writerows((row.day.isoformat(), row.symbol, row.expiry.isoformat(), row.kind, row.strike,
                          row.value, row.volume, row.open_interest) for row in rows)
    temporary.replace(marker)


def read_cache(marker: Path, stamp: Sequence[str]) -> list[PanelRow] | None:
    """Cached rows, or None when the file does not open with ``stamp`` (stale, or the old layout)."""
    with marker.open(encoding="utf-8", newline="") as handle:
        reader = csv.reader(handle)
        if next(reader, None) != list(stamp) or next(reader, None) != list(PANEL_FIELDS):
            return None
        return [PanelRow(dt.date.fromisoformat(day), symbol, dt.date.fromisoformat(expiry), kind,
                         to_float(strike), to_float(close), to_float(contracts), to_float(open_interest))
                for day, symbol, expiry, kind, strike, close, contracts, open_interest in reader]


def cached_panel_rows(path: Path, cache_dir: Path | None) -> list[PanelRow]:
    """Rows for one archive, from ``<cache_dir>/<archive name>.csv`` while that still matches it."""
    if cache_dir is None:
        return panel_rows(path)
    marker = cache_dir / (path.name + ".csv")
    stamp = cache_stamp(path)
    cached = read_cache(marker, stamp) if marker.exists() else None
    if cached is not None:
        return cached
    rows = panel_rows(path)
    write_cache(marker, stamp, rows)
    return rows


def load_panel(raw_dir: Path, cache_dir: Path | None) -> dict[ExpiryKey, ExpiryPanel]:
    settles: dict[ExpiryKey, float] = {}
    chains: dict[ExpiryKey, DayChains] = {}
    for path in sorted(raw_dir.glob(ARCHIVE_GLOB)):
        for row in cached_panel_rows(path, cache_dir):
            key = (row.symbol, row.expiry)
            days = chains.setdefault(key, {})
            if row.kind == KIND_FUTURE:
                settles[key] = row.value
            else:
                days.setdefault(row.day, {})[(row.strike, row.kind)] = Leg(row.value, row.volume,
                                                                           row.open_interest)
    return {key: ExpiryPanel(settles.get(key, math.nan), days) for key, days in chains.items()}


# ------------------------------------------------------------------- measure

def regime_code(day: dt.date) -> int:
    if day < OPT_OUT_START:
        return 1
    return 2 if day < TAX_CHANGE else 3


def band_values(chain: Mapping[tuple[float, str], Leg], spot: float, two_taxes: float,
                band: Band) -> tuple[float | None, float | None]:
    """Box discount in points and as a share of two old tax charges, rounded as published."""
    box = box_discount(chain, spot, band).box
    if math.isnan(box):
        return None, None
    return round(box, 2), round(box / two_taxes, 4)


def interest_values(entry: ExpiryPanel, expiry: dt.date,
                    spot: float) -> tuple[float | None, float | None, float | None]:
    """Retained open interest in and out of the money, and the log of their ratio.

    All None unless the previous trading day is on file: the nearest earlier
    day must lie within ``MAX_PRIOR_DAY_GAP`` calendar days of the expiry. The
    log gap alone is None when either share is zero.
    """
    earlier = [day for day in entry.days if day < expiry]
    if not earlier or (expiry - max(earlier)).days > MAX_PRIOR_DAY_GAP:
        return None, None, None
    today, prior = entry.days[expiry], entry.days[max(earlier)]
    itm = retained_interest(today, prior, spot, True, OI_BAND)
    otm = retained_interest(today, prior, spot, False, OI_BAND)
    if math.isnan(itm) or math.isnan(otm):
        return None, None, None
    log_gap = round(math.log(itm / otm), 4) if itm > 0 and otm > 0 else None
    return round(itm, 4), round(otm, 4), log_gap


def measure_expiry(symbol: str, expiry: dt.date, entry: ExpiryPanel) -> ExpiryRow | None:
    """The row for one index-expiry, or None when no main-band box can be formed."""
    today = entry.days.get(expiry)
    if not today:
        return None
    spot, source = entry.settle, SOURCE_FUTURE
    if not spot > 0:
        spot, source = implied_spot(today), SOURCE_IMPLIED
    if not spot > 0:
        return None
    two_taxes = 2 * OLD_RATE * spot
    boxes = {name: band_values(today, spot, two_taxes, band) for name, band in BANDS.items()}
    box_main, share_main = boxes[MAIN_BAND]
    if box_main is None or share_main is None:
        return None
    return ExpiryRow(expiry, symbol, REGIME_NAMES[regime_code(expiry)],
                     PERIOD_PRE if expiry < TAX_CHANGE else PERIOD_POST, round(spot, 2), source,
                     round(two_taxes, 2), box_main, share_main, *boxes["near"], *boxes["deep"],
                     *interest_values(entry, expiry, spot))


# ---------------------------------------------------------------- statistics

def by_date(rows: Sequence[ExpiryRow],
            pick: Callable[[ExpiryRow], float | None]) -> list[tuple[dt.date, float]]:
    """One value per expiry date: the mean across indices expiring that day."""
    grouped: dict[dt.date, list[float]] = {}
    for row in rows:
        value = pick(row)
        if value is not None:
            grouped.setdefault(row.date, []).append(value)
    return [(day, statistics.fmean(values)) for day, values in sorted(grouped.items())]


def mean_or_nan(values: Sequence[float]) -> float:
    return statistics.fmean(values) if values else math.nan


def median_or_nan(values: Sequence[float]) -> float:
    return statistics.median(values) if values else math.nan


def share_positive(values: Sequence[float]) -> float:
    return sum(value > 0 for value in values) / len(values) if values else math.nan


def summarise_headline(rows: Sequence[ExpiryRow]) -> Headline:
    pre = [row.share_main for row in rows if row.period == PERIOD_PRE]
    post = [row.share_main for row in rows if row.period == PERIOD_POST]
    return Headline(n_pre=len(pre), n_post=len(post), mean_share_pre=mean_or_nan(pre),
                    median_share_pre=median_or_nan(pre), mean_share_post=mean_or_nan(post),
                    median_share_post=median_or_nan(post), share_positive_pre=share_positive(pre))


def summarise_group(code: int, symbol: str, chosen: Sequence[ExpiryRow]) -> GroupSummary:
    shares = [row.share_main for row in chosen]
    boxes = [row.box_main for row in chosen]
    itm = [row.oi_itm for row in chosen if row.oi_itm is not None]
    otm = [row.oi_otm for row in chosen if row.oi_otm is not None]
    return GroupSummary(regime=code, regime_label=REGIME_LABELS[code], symbol=symbol, n=len(chosen),
                        mean_share=statistics.fmean(shares), median_share=statistics.median(shares),
                        share_positive=share_positive(shares), mean_box=statistics.fmean(boxes),
                        median_box=statistics.median(boxes),
                        oi_itm_mean=statistics.fmean(itm) if itm else None,
                        oi_otm_mean=statistics.fmean(otm) if otm else None)


def summarise_groups(rows: Sequence[ExpiryRow]) -> tuple[GroupSummary, ...]:
    """Regime by index, in regime then index order; empty groups are left out."""
    groups: list[GroupSummary] = []
    for code, name in REGIME_NAMES.items():
        for symbol in SYMBOLS:
            chosen = [row for row in rows if row.regime == name and row.symbol == symbol]
            if chosen:
                groups.append(summarise_group(code, symbol, chosen))
    return tuple(groups)


def main_window_welch_t(rows: Sequence[ExpiryRow]) -> float:
    start, end = MAIN_WINDOW
    inside = [row for row in rows if start <= row.date <= end]
    return welch_t([row.share_main for row in inside if row.period == PERIOD_PRE],
                   [row.share_main for row in inside if row.period == PERIOD_POST])


# ----------------------------------------------------------------------- run

def run_test_a(raw_dir: Path, cache_dir: Path | None = None) -> TestAResult:
    """Measure every index-expiry found in ``raw_dir`` and test the break at the tax change.

    ``raw_dir`` holds one bhavcopy zip per trading day (either layout). With a
    ``cache_dir``, the lines kept from each archive are stored there and reused
    for as long as the archive's size and modification time, the symbol list
    and the extraction settings are the ones the cache file records.
    """
    if not raw_dir.is_dir():
        raise FileNotFoundError(f"raw folder not found: {raw_dir}")
    if cache_dir is not None:
        cache_dir.mkdir(parents=True, exist_ok=True)
    panel = load_panel(raw_dir, cache_dir)
    ordered = sorted(panel.items(), key=lambda item: (item[0][1], item[0][0]))
    measured = (measure_expiry(symbol, expiry, entry) for (symbol, expiry), entry in ordered)
    rows = tuple(row for row in measured if row is not None)
    shares = by_date(rows, lambda row: row.share_main)
    log_gaps = by_date(rows, lambda row: row.oi_log_gap)
    return TestAResult(
        rows=rows,
        headline=summarise_headline(rows),
        groups=summarise_groups(rows),
        box_share_placebo=placebo_test(shares, TAX_CHANGE, PLACEBO_WINDOW),
        oi_log_gap_placebo=placebo_test(log_gaps, TAX_CHANGE, PLACEBO_WINDOW),
        main_window_welch_t=main_window_welch_t(rows),
    )
