"""Test B: the daily gap between the Nifty future and its option-implied synthetic.

W = F - [K + exp(rT) (C - P)], taken as the median over liquid strikes near
the money for the nearest future with 8 to 45 days to run, and scaled to an
index level of 25,000. The futures STT rise of 1 Apr 2026 widens the no-trade
band on one side only, so the test compares the distribution of W before and
after that date.

Untraded strikes carry stale closes in the exchange files, so both legs of a
strike must have traded at least ``MIN_LOTS`` contracts.
"""
from __future__ import annotations

import datetime as dt
import math
import statistics
from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import ClassVar, NamedTuple

from frictionband.ingest.bhavcopy import KIND_FUTURE, Quote, read_quotes
from frictionband.study.measure import CALL, PUT, parity_gap, quantile, welch_t

SYMBOL = "NIFTY"
FUTURES_TAX_CHANGE = dt.date(2026, 4, 1)
MIN_LOTS = 500
STRIKE_BAND = 0.01             # strikes within 1% of the futures close
MIN_STRIKES = 3
MIN_DAYS = 8                   # calendar days to expiry
MAX_DAYS = 45
DAYS_PER_YEAR = 365
REFERENCE_LEVEL = 25_000.0
DEFAULT_ANNUAL_RATE = 0.055
PERIOD_PRE = "pre"
PERIOD_POST = "post"
ARCHIVE_GLOB = "*.zip"


class PriceLots(NamedTuple):
    close: float
    lots: float


@dataclass(frozen=True)
class DayBook:
    """Nifty futures and options on one trading day."""

    day: dt.date
    futures: Mapping[dt.date, PriceLots]
    options: Mapping[tuple[dt.date, float, str], PriceLots]
    futures_units: float
    options_units: float
    futures_open_interest: float


@dataclass(frozen=True)
class WedgeDay:
    """One trading day; the fields of the pilot's test_b_wedge CSV."""

    date: dt.date
    period: str
    expiry: dt.date
    days_to_expiry: int
    future: float
    n_strikes: int
    gap_median_scaled: float
    gap_iqr_scaled: float
    futures_units: float
    options_units: float
    futures_open_interest: float


@dataclass(frozen=True)
class WedgeSummary:
    n: int
    mean: float
    p10: float
    p20: float
    p50: float
    p80: float
    p90: float


@dataclass(frozen=True)
class TestBResult:
    __test__: ClassVar[bool] = False   # not a pytest class, whatever the name suggests

    days: tuple[WedgeDay, ...]
    pre: WedgeSummary | None           # None: no usable day on that side of the event
    post: WedgeSummary | None
    welch_t: float                     # mean gap, post minus pre
    annual_rate: float
    event: dt.date = FUTURES_TAX_CHANGE
    reference_level: float = REFERENCE_LEVEL


def day_book(quotes: Iterable[Quote]) -> DayBook | None:
    """Collect one day's quotes; None if there are none."""
    futures: dict[dt.date, PriceLots] = {}
    options: dict[tuple[dt.date, float, str], PriceLots] = {}
    futures_units = options_units = futures_open_interest = 0.0
    day: dt.date | None = None
    for quote in quotes:
        day = day or quote.day
        units = quote.volume * (math.nan if quote.lot_size is None else quote.lot_size)
        if quote.kind == KIND_FUTURE:
            futures[quote.expiry] = PriceLots(quote.close, quote.volume)
            futures_units += units
            futures_open_interest += quote.open_interest
        else:
            options[(quote.expiry, quote.strike, quote.kind)] = PriceLots(quote.close, quote.volume)
            options_units += units
    if day is None:
        return None
    return DayBook(day, futures, options, futures_units, options_units, futures_open_interest)


def strike_gaps(book: DayBook, expiry: dt.date, future: float, rate: float) -> list[float]:
    """Parity gap at each strike near the money whose call and put both traded enough."""
    years = (expiry - book.day).days / DAYS_PER_YEAR
    gaps: list[float] = []
    for (option_expiry, strike, kind), (call, call_lots) in book.options.items():
        if option_expiry != expiry or kind != CALL or abs(strike - future) > STRIKE_BAND * future:
            continue
        put, put_lots = book.options.get((expiry, strike, PUT), PriceLots(math.nan, 0.0))
        if call_lots >= MIN_LOTS and put_lots >= MIN_LOTS:
            gaps.append(parity_gap(future, strike, call, put, rate, years))
    return gaps


def first_book_per_day(books: Iterable[DayBook | None]) -> Iterator[DayBook]:
    """Drop empty books and every book after the first for a trade date already seen."""
    seen: set[dt.date] = set()
    for book in books:
        if book is not None and book.day not in seen:
            seen.add(book.day)
            yield book


def wedge_day(book: DayBook, rate: float) -> WedgeDay | None:
    """The day's scaled median gap, or None without a priced eligible future or enough strikes."""
    eligible = [expiry for expiry in sorted(book.futures) if MIN_DAYS <= (expiry - book.day).days <= MAX_DAYS]
    if not eligible:
        return None
    expiry = eligible[0]
    future = book.futures[expiry].close
    if not (math.isfinite(future) and future > 0):
        return None
    gaps = strike_gaps(book, expiry, future, rate)
    if len(gaps) < MIN_STRIKES:
        return None
    scale = REFERENCE_LEVEL / future
    return WedgeDay(
        date=book.day,
        period=PERIOD_PRE if book.day < FUTURES_TAX_CHANGE else PERIOD_POST,
        expiry=expiry,
        days_to_expiry=(expiry - book.day).days,
        future=future,
        n_strikes=len(gaps),
        gap_median_scaled=round(statistics.median(gaps) * scale, 2),
        gap_iqr_scaled=round((quantile(gaps, 0.75) - quantile(gaps, 0.25)) * scale, 2),
        futures_units=book.futures_units,
        options_units=book.options_units,
        futures_open_interest=book.futures_open_interest,
    )


def summarise(gaps: Sequence[float]) -> WedgeSummary | None:
    if not gaps:
        return None
    return WedgeSummary(n=len(gaps), mean=statistics.fmean(gaps), p10=quantile(gaps, 0.1),
                        p20=quantile(gaps, 0.2), p50=quantile(gaps, 0.5), p80=quantile(gaps, 0.8),
                        p90=quantile(gaps, 0.9))


def run_test_b(raw_dir: Path, annual_rate: float = DEFAULT_ANNUAL_RATE) -> TestBResult:
    """Measure the gap on every trading day found in ``raw_dir`` and summarise each side of the event.

    ``raw_dir`` holds one UDiFF bhavcopy zip per trading day; ``annual_rate`` is
    the continuously compounded rate used to carry the option leg to expiry. If
    a trade date is on file more than once, the first archive in file-name
    order is the one used.
    """
    if not raw_dir.is_dir():
        raise FileNotFoundError(f"raw folder not found: {raw_dir}")
    books = (day_book(read_quotes(path, (SYMBOL,))) for path in sorted(raw_dir.glob(ARCHIVE_GLOB)))
    measured = (wedge_day(book, annual_rate) for book in first_book_per_day(books))
    days = tuple(sorted((row for row in measured if row is not None), key=lambda row: row.date))
    pre = [row.gap_median_scaled for row in days if row.period == PERIOD_PRE]
    post = [row.gap_median_scaled for row in days if row.period == PERIOD_POST]
    return TestBResult(days=days, pre=summarise(pre), post=summarise(post), welch_t=welch_t(post, pre),
                       annual_rate=annual_rate)
