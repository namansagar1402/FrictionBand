"""Statutory no-arbitrage bounds implied by the cost regime.

All parity and box figures are in index points per unit. They count statutory
charges only (STT, exchange charge, SEBI fee, investor-protection levy, stamp
duty); GST and brokerage are left out.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import date
from typing import Any

from frictionband.costs._checks import require_non_negative, require_positive, require_positive_int
from frictionband.costs.engine import (
    Instrument,
    OptionType,
    Side,
    charge_rates,
    exercise_stt,
    intrinsic_value,
    resolve_snapshot,
)
from frictionband.costs.regime import EXERCISE_BASE_SETTLEMENT, RegimeSnapshot, RegimeTable


@dataclass(frozen=True)
class ExerciseChoice:
    """Exercise versus sell for an option at expiry, for the whole quantity."""

    intrinsic: float
    exercise_tax: float
    net_if_exercised: float
    sale_cost: float
    net_if_sold: float
    better: Side
    trap: bool

    def as_dict(self) -> dict[str, Any]:
        """A JSON-serialisable copy; ``better`` becomes ``"exercise"`` or ``"sell"``."""
        return {**asdict(self), "better": self.better.value}


def _leg_cost(snapshot: RegimeSnapshot, instrument: Instrument, side: Side, price: float) -> float:
    return charge_rates(snapshot, instrument, side).statutory * price


def _expected_exercise_tax(
    snapshot: RegimeSnapshot, future: float, long_option_price: float, exercise_probability: float
) -> float:
    """Expected STT on exercising the long option, per unit, as seen at entry."""
    rate = snapshot.stt.option_exercise
    if snapshot.stt.option_exercise_base == EXERCISE_BASE_SETTLEMENT:
        return rate * future * exercise_probability
    return rate * long_option_price


def parity_bounds(
    on: date,
    *,
    future: float,
    strike: float,
    call: float,
    put: float,
    long_future_exit_taxed: bool,
    exercise_probability: float = 0.5,
    table: RegimeTable | None = None,
) -> tuple[float, float]:
    """(lower, upper) statutory band for W = F - [K + e^{rT}(C - P)], held to expiry.

    Upper: futures rich (sell future, buy call, sell put). Lower: futures cheap
    (buy future, sell call, buy put), negated. ``strike`` is validated but does
    not enter the band, which depends only on the three traded prices.
    """
    require_positive("future", future)
    require_positive("strike", strike)
    require_non_negative("call", call)
    require_non_negative("put", put)
    require_non_negative("exercise_probability", exercise_probability)
    if exercise_probability > 1:
        raise ValueError(f"exercise_probability must be between 0 and 1, got {exercise_probability!r}")
    snapshot = resolve_snapshot(on, table)
    upper = (
        _leg_cost(snapshot, Instrument.FUTURE, Side.SELL, future)
        + _leg_cost(snapshot, Instrument.OPTION, Side.SELL, put)
        + _leg_cost(snapshot, Instrument.OPTION, Side.BUY, call)
        + _expected_exercise_tax(snapshot, future, call, exercise_probability)
    )
    lower = (
        _leg_cost(snapshot, Instrument.FUTURE, Side.BUY, future)
        + _leg_cost(snapshot, Instrument.OPTION, Side.SELL, call)
        + _leg_cost(snapshot, Instrument.OPTION, Side.BUY, put)
        + _expected_exercise_tax(snapshot, future, put, exercise_probability)
    )
    if long_future_exit_taxed:
        lower += snapshot.stt.futures_sale * future
    return (0.0 - lower, upper)


def box_bound(
    on: date,
    *,
    spot: float,
    lower_strike: float,
    upper_strike: float,
    table: RegimeTable | None = None,
) -> float:
    """Most a box can close below its payoff because its legs are taxed on exercise.

    The box is a call at ``lower_strike`` and a put at ``upper_strike``, so
    ``spot`` must lie between the strikes. A leg exactly at the money has no
    intrinsic value and is not exercised: on the settlement base only legs
    strictly in the money carry the tax.
    """
    require_positive("spot", spot)
    require_positive("lower_strike", lower_strike)
    require_positive("upper_strike", upper_strike)
    if lower_strike >= upper_strike:
        raise ValueError(f"lower_strike {lower_strike!r} must be below upper_strike {upper_strike!r}")
    if not lower_strike <= spot <= upper_strike:
        raise ValueError(
            f"spot {spot!r} must lie between the strikes {lower_strike!r} and {upper_strike!r} "
            "for neither box leg to be out of the money"
        )
    snapshot = resolve_snapshot(on, table)
    rate = snapshot.stt.option_exercise
    if snapshot.stt.option_exercise_base == EXERCISE_BASE_SETTLEMENT:
        legs_exercised = int(spot > lower_strike) + int(spot < upper_strike)
        return legs_exercised * rate * spot
    return rate * (upper_strike - lower_strike)


def exercise_or_sell(
    on: date,
    *,
    spot: float,
    strike: float,
    option_type: OptionType,
    sale_price: float,
    quantity: int = 1,
    table: RegimeTable | None = None,
) -> ExerciseChoice:
    """Compare letting an option be exercised at ``spot`` with selling it at ``sale_price``.

    ``trap`` is set when exercising nets less than zero: the exercise tax exceeds
    the intrinsic value. Selling is ``better`` only when it nets strictly more.
    ``sale_cost`` is every statutory charge on the seller's turnover: STT on
    premium, exchange charge, SEBI fee and investor-protection levy.
    """
    require_positive("spot", spot)
    require_positive("strike", strike)
    require_non_negative("sale_price", sale_price)
    require_positive_int("quantity", quantity)
    snapshot = resolve_snapshot(on, table)
    exercise_tax = exercise_stt(
        snapshot, settlement_price=spot, strike=strike, option_type=option_type, quantity=quantity
    )
    intrinsic = intrinsic_value(option_type, settlement_price=spot, strike=strike) * quantity
    proceeds = sale_price * quantity
    sale_cost = _leg_cost(snapshot, Instrument.OPTION, Side.SELL, proceeds)
    net_if_exercised = intrinsic - exercise_tax
    net_if_sold = proceeds - sale_cost
    return ExerciseChoice(
        intrinsic=intrinsic,
        exercise_tax=exercise_tax,
        net_if_exercised=net_if_exercised,
        sale_cost=sale_cost,
        net_if_sold=net_if_sold,
        better=Side.SELL if net_if_sold > net_if_exercised else Side.EXERCISE,
        trap=net_if_exercised < 0.0,
    )
