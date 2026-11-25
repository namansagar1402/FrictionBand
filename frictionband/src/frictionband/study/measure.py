"""Pure measurement functions shared by the tests.

A chain maps (strike, "CE" | "PE") to a :class:`Leg` for one index, expiry and
day. Depth is how far a leg is in the money, in index points; depth limits are
written either as multiples of the old exercise tax (0.125% of the index) or as
a fraction of the index.
"""
from __future__ import annotations

import math
import statistics
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import NamedTuple

OLD_RATE = 0.00125             # exercise STT on full contract value, until 31 Aug 2019
MIN_CONTRACTS = 100            # thinnest leg admitted to a box
IMPLIED_SPOT_STRIKES = 5       # traded pairs used to imply the index level
CALL = "CE"
PUT = "PE"


class Leg(NamedTuple):
    close: float
    volume: float              # contracts traded
    open_interest: float


Chain = Mapping[tuple[float, str], Leg]
NO_LEG = Leg(math.nan, 0.0, 0.0)


@dataclass(frozen=True)
class DepthLimit:
    """A depth in the money: so many old tax charges, or else a fraction of the index."""

    taxes: float | None = None
    fraction: float | None = None

    def points(self, spot: float, old_rate: float = OLD_RATE) -> float:
        if self.taxes is not None:
            return self.taxes * old_rate * spot
        if self.fraction is None:
            raise ValueError("a depth limit needs either taxes or fraction")
        return self.fraction * spot


@dataclass(frozen=True)
class Band:
    low: DepthLimit
    high: DepthLimit

    def limits(self, spot: float, old_rate: float = OLD_RATE) -> tuple[float, float]:
        return self.low.points(spot, old_rate), self.high.points(spot, old_rate)


class BoxDiscount(NamedTuple):
    box: float                 # points by which the average box closes below its payoff
    n_calls: int
    n_puts: int


def depth(strike: float, kind: str, spot: float) -> float:
    return spot - strike if kind == CALL else strike - spot


def implied_spot(chain: Chain, strikes: int = IMPLIED_SPOT_STRIKES) -> float:
    """Index level implied by the strikes where traded call and put prices are closest."""
    candidates = []
    for (strike, kind), (call, volume, _) in chain.items():
        if kind != CALL or volume <= 0:
            continue
        put, put_volume, _ = chain.get((strike, PUT), NO_LEG)
        if put_volume > 0:
            candidates.append((abs(call - put), strike + call - put))
    nearest = sorted(candidates)[:strikes]
    return statistics.median(level for _, level in nearest) if nearest else math.nan


def box_discount(chain: Chain, spot: float, band: Band, old_rate: float = OLD_RATE,
                 min_contracts: float = MIN_CONTRACTS) -> BoxDiscount:
    """mean(K_put) - mean(K_call) - mean(C) - mean(P) over traded in-the-money legs in the band.

    A box of an in-the-money call at K1 and put at K2 pays K2 - K1 at expiry, so
    this is the average discount of such boxes to their payoff. NaN if either
    side has no eligible leg.
    """
    low, high = band.limits(spot, old_rate)
    calls: list[tuple[float, float]] = []
    puts: list[tuple[float, float]] = []
    for (strike, kind), (close, volume, _) in chain.items():
        if low <= depth(strike, kind, spot) <= high and volume >= min_contracts and close > 0:
            (calls if kind == CALL else puts).append((strike, close))
    if not calls or not puts:
        return BoxDiscount(math.nan, len(calls), len(puts))
    mean = statistics.fmean
    box = (mean(k for k, _ in puts) - mean(k for k, _ in calls)
           - mean(c for _, c in calls) - mean(p for _, p in puts))
    return BoxDiscount(box, len(calls), len(puts))


def retained_interest(today: Chain, prior: Chain, spot: float, in_the_money: bool, band: Band,
                      old_rate: float = OLD_RATE) -> float:
    """Open interest left at the expiry close as a share of the previous day's.

    Summed over strikes whose depth in (or, if not ``in_the_money``, out of)
    the money lies in the band and that had open interest the day before.
    """
    low, high = band.limits(spot, old_rate)
    now = before = 0.0
    for (strike, kind), (_, _, interest) in today.items():
        signed = depth(strike, kind, spot)
        if low <= (signed if in_the_money else -signed) <= high:
            previous = prior.get((strike, kind), NO_LEG).open_interest
            if previous > 0:
                now, before = now + interest, before + previous
    return now / before if before > 0 else math.nan


def parity_gap(future: float, strike: float, call: float, put: float, rate: float, years: float) -> float:
    """Future minus the synthetic forward K + exp(rT)(C - P); positive when the future is dear."""
    return future - (strike + math.exp(rate * years) * (call - put))


def quantile(values: Sequence[float], q: float) -> float:
    """Linearly interpolated quantile (q in [0, 1]); NaN for an empty sample."""
    ordered = sorted(values)
    if not ordered:
        return math.nan
    position = q * (len(ordered) - 1)
    low = math.floor(position)
    high = math.ceil(position)
    return ordered[low] + (ordered[high] - ordered[low]) * (position - low)


def welch_t(first: Sequence[float], second: Sequence[float]) -> float:
    """Welch's t statistic for mean(first) - mean(second); NaN if it is undefined."""
    if len(first) < 2 or len(second) < 2:
        return math.nan
    spread = statistics.variance(first) / len(first) + statistics.variance(second) / len(second)
    if spread <= 0:
        return math.nan
    return (statistics.fmean(first) - statistics.fmean(second)) / math.sqrt(spread)
