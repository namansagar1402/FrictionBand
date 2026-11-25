"""Placebo-date inference for a break in a dated series.

The shift at a break is the mean of the ``window`` observations before it
minus the mean of the ``window`` observations from it onward. The real shift
is ranked among the shifts at every other break whose two windows stay clear
of the real break, giving a permutation-style p-value.
"""
from __future__ import annotations

import datetime as dt
import statistics
from collections.abc import Sequence
from dataclasses import dataclass


@dataclass(frozen=True)
class PlaceboShift:
    day: dt.date               # first observation after the placebo break
    shift: float


@dataclass(frozen=True)
class PlaceboResult:
    actual: float              # shift at the real event
    p_value: float             # (1 + placebos at least as extreme) / (1 + placebos)
    n_placebos: int
    independent_windows: int   # non-overlapping two-sided windows that fit in the series
    largest_placebo: float
    largest_placebo_date: dt.date
    shifts: tuple[PlaceboShift, ...]
    window: int


def break_shift(series: Sequence[float], index: int, window: int) -> float:
    """Mean of the window before ``index`` minus the mean of the window starting at it."""
    return statistics.fmean(series[index - window:index]) - statistics.fmean(series[index:index + window])


def placebo_test(dated: Sequence[tuple[dt.date, float]], event: dt.date, window: int) -> PlaceboResult | None:
    """Rank the real before-minus-after shift among shifts at every clean placebo break.

    ``dated`` must be in date order. Returns None when a full window does not
    fit on both sides of the event or no placebo break is clear of it.
    """
    days = [day for day, _ in dated]
    series = [value for _, value in dated]
    real = next((index for index, day in enumerate(days) if day >= event), None)
    if real is None or real < window or real + window > len(series):
        return None
    actual = break_shift(series, real, window)
    shifts = tuple(PlaceboShift(days[index], break_shift(series, index, window))
                   for index in range(window, len(series) - window + 1)
                   if index + window <= real or index - window >= real)
    if not shifts:
        return None
    extreme = sum(abs(item.shift) >= abs(actual) for item in shifts)
    largest = max(shifts, key=lambda item: abs(item.shift))
    span = 2 * window
    return PlaceboResult(actual=actual, p_value=(1 + extreme) / (1 + len(shifts)), n_placebos=len(shifts),
                         independent_windows=real // span + (len(series) - real) // span,
                         largest_placebo=largest.shift, largest_placebo_date=largest.day,
                         shifts=shifts, window=window)
