"""Per-trade cost breakdown under the regime in force on the trade date.

STT is side-specific: the option seller pays on premium, the option buyer pays
on exercise, and only the futures seller pays on traded value. Exchange charge,
SEBI fee and the investor-protection levy fall on both sides; stamp duty on the
buyer only; GST on brokerage plus those three fees. Nothing is rounded here.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import date
from enum import Enum
from typing import Any

from frictionband.costs._checks import (
    require_member,
    require_non_negative,
    require_positive,
    require_positive_int,
)
from frictionband.costs.regime import (
    EXERCISE_BASE_SETTLEMENT,
    RegimeSnapshot,
    RegimeTable,
    SegmentRegime,
    default_table,
)


class Instrument(Enum):
    OPTION = "option"
    FUTURE = "future"


class Side(Enum):
    BUY = "buy"
    SELL = "sell"
    EXERCISE = "exercise"


class OptionType(Enum):
    CALL = "call"
    PUT = "put"


@dataclass(frozen=True)
class ChargeRates:
    """Rates per unit of turnover for one traded leg (GST and brokerage excluded)."""

    stt: float
    exchange_charge: float
    sebi_fee: float
    ipft: float
    stamp_duty: float

    @property
    def statutory(self) -> float:
        """Sum of all five rates."""
        return self.stt + self.exchange_charge + self.sebi_fee + self.ipft + self.stamp_duty


@dataclass(frozen=True)
class RegimeDates:
    """The ``effective_from`` date of the regime entry used for each series."""

    stt: date
    exchange_charge: date
    ipft: date
    sebi_fee: date
    stamp_duty: date
    gst: date

    def as_dict(self) -> dict[str, str]:
        """ISO-formatted dates keyed by series name."""
        return {name: day.isoformat() for name, day in asdict(self).items()}


@dataclass(frozen=True)
class CostBreakdown:
    """Itemised cost of one trade or exercise, in rupees for the whole quantity."""

    stt: float
    exchange_charge: float
    sebi_fee: float
    ipft: float
    stamp_duty: float
    gst: float
    brokerage: float
    total: float
    turnover: float
    regime_dates: RegimeDates

    def as_dict(self) -> dict[str, Any]:
        """A JSON-serialisable copy; ``regime_dates`` holds ISO date strings."""
        return {**asdict(self), "regime_dates": self.regime_dates.as_dict()}


def resolve_snapshot(on: date, table: RegimeTable | None = None) -> RegimeSnapshot:
    """Rates in force on ``on`` from ``table``, or from the default table if None."""
    return (table if table is not None else default_table()).at(on)


def charge_rates(snapshot: RegimeSnapshot, instrument: Instrument, side: Side) -> ChargeRates:
    """Rates on turnover for a BUY or SELL leg; all zero for EXERCISE (taxed on its own base)."""
    require_member("instrument", instrument, Instrument)
    require_member("side", side, Side)
    if side is Side.EXERCISE:
        return ChargeRates(stt=0.0, exchange_charge=0.0, sebi_fee=0.0, ipft=0.0, stamp_duty=0.0)
    is_option = instrument is Instrument.OPTION
    sale_stt = snapshot.stt.option_sale if is_option else snapshot.stt.futures_sale
    return ChargeRates(
        stt=sale_stt if side is Side.SELL else 0.0,
        exchange_charge=_segment_rate(snapshot.exchange_charge, is_option),
        sebi_fee=snapshot.sebi_fee.rate,
        ipft=_segment_rate(snapshot.ipft, is_option),
        stamp_duty=_segment_rate(snapshot.stamp_duty, is_option) if side is Side.BUY else 0.0,
    )


def _segment_rate(regime: SegmentRegime, is_option: bool) -> float:
    return regime.options if is_option else regime.futures


def intrinsic_value(option_type: OptionType, *, settlement_price: float, strike: float) -> float:
    """Per-unit exercise value, floored at zero."""
    require_member("option_type", option_type, OptionType)
    gap = settlement_price - strike if option_type is OptionType.CALL else strike - settlement_price
    return max(gap, 0.0)


def exercise_stt(
    snapshot: RegimeSnapshot,
    *,
    settlement_price: float,
    strike: float,
    option_type: OptionType,
    quantity: int = 1,
) -> float:
    """STT the option buyer pays on exercise; zero unless the option is in the money."""
    require_positive("settlement_price", settlement_price)
    require_positive("strike", strike)
    require_positive_int("quantity", quantity)
    intrinsic = intrinsic_value(option_type, settlement_price=settlement_price, strike=strike)
    if intrinsic <= 0.0:
        return 0.0
    on_settlement = snapshot.stt.option_exercise_base == EXERCISE_BASE_SETTLEMENT
    base = settlement_price if on_settlement else intrinsic
    return snapshot.stt.option_exercise * base * quantity


def compute_costs(
    instrument: Instrument,
    side: Side,
    on: date,
    price: float,
    quantity: int,
    *,
    brokerage: float = 0.0,
    settlement_price: float | None = None,
    strike: float | None = None,
    option_type: OptionType | None = None,
    table: RegimeTable | None = None,
) -> CostBreakdown:
    """Itemise the cost of one trade (BUY/SELL) or one option exercise (EXERCISE).

    ``price`` is the premium for options and the traded price for futures;
    turnover is ``price x quantity``. On EXERCISE no charge is levied on
    turnover: STT is computed from ``settlement_price``, ``strike`` and
    ``option_type`` on the base the regime prescribes.
    """
    require_member("instrument", instrument, Instrument)
    require_member("side", side, Side)
    require_positive("price", price)
    require_positive_int("quantity", quantity)
    require_non_negative("brokerage", brokerage)
    snapshot = resolve_snapshot(on, table)
    turnover = float(price) * quantity
    rates = charge_rates(snapshot, instrument, side)
    stt = rates.stt * turnover
    if side is Side.EXERCISE:
        stt = _exercise_stt_checked(snapshot, instrument, settlement_price, strike, option_type, quantity)
    exchange_charge = rates.exchange_charge * turnover
    sebi_fee = rates.sebi_fee * turnover
    ipft = rates.ipft * turnover
    stamp_duty = rates.stamp_duty * turnover
    gst = snapshot.gst.rate * (brokerage + exchange_charge + sebi_fee + ipft)
    return CostBreakdown(
        stt=stt,
        exchange_charge=exchange_charge,
        sebi_fee=sebi_fee,
        ipft=ipft,
        stamp_duty=stamp_duty,
        gst=gst,
        brokerage=float(brokerage),
        total=stt + exchange_charge + sebi_fee + ipft + stamp_duty + gst + brokerage,
        turnover=turnover,
        regime_dates=RegimeDates(**snapshot.effective_dates()),
    )


def _exercise_stt_checked(
    snapshot: RegimeSnapshot,
    instrument: Instrument,
    settlement_price: float | None,
    strike: float | None,
    option_type: OptionType | None,
    quantity: int,
) -> float:
    if instrument is not Instrument.OPTION:
        raise ValueError("Side.EXERCISE applies only to Instrument.OPTION")
    required = {"settlement_price": settlement_price, "strike": strike, "option_type": option_type}
    missing = [name for name, value in required.items() if value is None]
    if missing:
        raise ValueError(f"Side.EXERCISE requires {', '.join(missing)}")
    return exercise_stt(
        snapshot,
        settlement_price=settlement_price,  # type: ignore[arg-type]
        strike=strike,  # type: ignore[arg-type]
        option_type=option_type,  # type: ignore[arg-type]
        quantity=quantity,
    )
