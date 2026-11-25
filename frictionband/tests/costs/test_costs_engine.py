"""Golden values, regime boundaries and invariants for compute_costs."""

from __future__ import annotations

import dataclasses
import itertools
import json
from datetime import date

import pytest

from frictionband.costs import (
    CostBreakdown,
    Instrument,
    OptionType,
    RegimeTable,
    Side,
    compute_costs,
    exercise_stt,
    intrinsic_value,
)

GOLDEN_DAY = date(2026, 11, 15)
ITEM_NAMES = ("stt", "exchange_charge", "sebi_fee", "ipft", "stamp_duty", "gst", "brokerage")
SAMPLE_DAYS = (
    date(2016, 6, 1),
    date(2018, 3, 15),
    date(2019, 8, 31),
    date(2019, 9, 1),
    date(2021, 6, 30),
    date(2023, 12, 29),
    date(2025, 12, 1),
    date(2026, 11, 15),
)


def _exercise(
    on: date, settlement: float, strike: float, option_type: OptionType, quantity: int = 1
) -> CostBreakdown:
    return compute_costs(
        Instrument.OPTION,
        Side.EXERCISE,
        on,
        price=10.0,
        quantity=quantity,
        settlement_price=settlement,
        strike=strike,
        option_type=option_type,
    )


def _all_breakdowns(on: date, quantity: int = 65) -> list[CostBreakdown]:
    trades = [
        compute_costs(instrument, side, on, price, quantity, brokerage=20.0)
        for instrument, price in ((Instrument.OPTION, 150.0), (Instrument.FUTURE, 25000.0))
        for side in (Side.BUY, Side.SELL)
    ]
    exercises = [
        _exercise(on, settlement, 25000.0, option_type, quantity)
        for settlement, option_type in itertools.product((24900.0, 25000.0, 25100.0), OptionType)
    ]
    return trades + exercises


# ------------------------------------------------------------ golden values


def test_golden_option_sale_on_2026_11_15() -> None:
    result = compute_costs(Instrument.OPTION, Side.SELL, GOLDEN_DAY, 150.0, 65, brokerage=20.0)

    assert result.turnover == 9750.0
    assert result.exchange_charge == pytest.approx(3.464175, rel=1e-12)
    assert result.sebi_fee == pytest.approx(0.00975, rel=1e-12)
    assert result.ipft == pytest.approx(0.00000975, rel=1e-12)
    assert result.gst == pytest.approx(0.18 * (20 + 3.464175 + 0.00975 + 0.00000975), rel=1e-12)
    assert result.stt == pytest.approx(14.625, rel=1e-12)
    assert result.stamp_duty == 0.0
    assert result.brokerage == 20.0
    assert result.total - result.stt == pytest.approx(27.6993, abs=1e-4)  # exact value 27.699243005
    assert result.total == pytest.approx(14.625 + 1.18 * (20 + 3.464175 + 0.00975 + 0.00000975), rel=1e-12)


def test_golden_future_sale_on_2026_11_15() -> None:
    result = compute_costs(Instrument.FUTURE, Side.SELL, GOLDEN_DAY, 25000.0, 65, brokerage=20.0)

    assert result.turnover == 1_625_000.0
    assert result.exchange_charge == pytest.approx(29.7375, rel=1e-12)
    assert result.sebi_fee == pytest.approx(1.625, rel=1e-12)
    assert result.ipft == pytest.approx(0.001625, rel=1e-12)
    assert result.gst == pytest.approx(0.18 * (20 + 29.7375 + 1.625 + 0.001625), rel=1e-12)
    assert result.stt == pytest.approx(812.5, rel=1e-12)
    assert result.stamp_duty == 0.0
    assert result.total - result.stt == pytest.approx(60.6097, abs=1e-4)  # exact value 60.6096675


def test_golden_option_purchase_pays_stamp_duty_but_no_stt() -> None:
    result = compute_costs(Instrument.OPTION, Side.BUY, GOLDEN_DAY, 150.0, 65, brokerage=20.0)

    assert result.stt == 0.0
    assert result.stamp_duty == pytest.approx(0.00003 * 9750, rel=1e-12)
    assert result.exchange_charge == pytest.approx(3.464175, rel=1e-12)


def test_breakdown_records_regime_dates_used() -> None:
    result = compute_costs(Instrument.OPTION, Side.SELL, GOLDEN_DAY, 150.0, 65)

    assert result.regime_dates.stt == date(2026, 4, 1)
    assert result.regime_dates.exchange_charge == date(2026, 3, 1)
    assert result.regime_dates.ipft == date(2026, 3, 1)
    assert result.regime_dates.sebi_fee == date(2019, 6, 1)
    assert result.regime_dates.stamp_duty == date(2020, 7, 1)
    assert result.regime_dates.gst == date(2017, 7, 1)


def test_as_dict_is_json_serialisable_and_complete() -> None:
    result = compute_costs(Instrument.FUTURE, Side.BUY, GOLDEN_DAY, 25000.0, 65, brokerage=20.0)

    payload = result.as_dict()

    assert json.loads(json.dumps(payload)) == payload
    assert set(payload) == {*ITEM_NAMES, "total", "turnover", "regime_dates"}
    assert payload["total"] == result.total
    assert payload["regime_dates"]["stt"] == "2026-04-01"


def test_breakdown_is_frozen() -> None:
    result = compute_costs(Instrument.OPTION, Side.SELL, GOLDEN_DAY, 150.0, 65)

    with pytest.raises(dataclasses.FrozenInstanceError):
        result.total = 0.0  # type: ignore[misc]


def test_explicit_table_overrides_default(zero_table_for) -> None:  # noqa: ANN001
    result = compute_costs(
        Instrument.OPTION, Side.SELL, GOLDEN_DAY, 150.0, 65, brokerage=20.0, table=zero_table_for("intrinsic")
    )

    assert result.total == 20.0
    assert result.stt == 0.0


# ------------------------------------------------------------ boundary days


def test_exercise_base_flips_from_settlement_to_intrinsic_on_2019_09_01() -> None:
    before = _exercise(date(2019, 8, 31), 11000.0, 10900.0, OptionType.CALL, quantity=75)
    after = _exercise(date(2019, 9, 1), 11000.0, 10900.0, OptionType.CALL, quantity=75)

    assert before.stt == pytest.approx(0.00125 * 11000.0 * 75, rel=1e-12)
    assert after.stt == pytest.approx(0.00125 * 100.0 * 75, rel=1e-12)
    assert before.regime_dates.stt == date(2016, 6, 1)
    assert after.regime_dates.stt == date(2019, 9, 1)


def test_put_exercise_uses_strike_minus_settlement_after_2019_09_01() -> None:
    result = _exercise(date(2019, 9, 5), 10900.0, 11000.0, OptionType.PUT, quantity=75)

    assert result.stt == pytest.approx(0.00125 * 100.0 * 75, rel=1e-12)


def test_sale_stt_and_exchange_charge_change_on_2024_10_01() -> None:
    option_before = compute_costs(Instrument.OPTION, Side.SELL, date(2024, 9, 30), 100.0, 50)
    option_after = compute_costs(Instrument.OPTION, Side.SELL, date(2024, 10, 1), 100.0, 50)
    future_before = compute_costs(Instrument.FUTURE, Side.SELL, date(2024, 9, 30), 25000.0, 50)
    future_after = compute_costs(Instrument.FUTURE, Side.SELL, date(2024, 10, 1), 25000.0, 50)

    assert option_before.stt == pytest.approx(0.000625 * 5000, rel=1e-12)
    assert option_after.stt == pytest.approx(0.001 * 5000, rel=1e-12)
    assert option_before.exchange_charge == pytest.approx(0.000495 * 5000, rel=1e-12)
    assert option_after.exchange_charge == pytest.approx(0.0003503 * 5000, rel=1e-12)
    assert future_before.stt == pytest.approx(0.000125 * 1_250_000, rel=1e-12)
    assert future_after.stt == pytest.approx(0.0002 * 1_250_000, rel=1e-12)
    assert future_before.exchange_charge == pytest.approx(0.0000188 * 1_250_000, rel=1e-12)
    assert future_after.exchange_charge == pytest.approx(0.0000173 * 1_250_000, rel=1e-12)


def test_stt_rates_change_on_2026_04_01() -> None:
    option_before = compute_costs(Instrument.OPTION, Side.SELL, date(2026, 3, 31), 100.0, 65)
    option_after = compute_costs(Instrument.OPTION, Side.SELL, date(2026, 4, 1), 100.0, 65)
    future_before = compute_costs(Instrument.FUTURE, Side.SELL, date(2026, 3, 31), 25000.0, 65)
    future_after = compute_costs(Instrument.FUTURE, Side.SELL, date(2026, 4, 1), 25000.0, 65)
    exercise_before = _exercise(date(2026, 3, 31), 25100.0, 25000.0, OptionType.CALL, quantity=65)
    exercise_after = _exercise(date(2026, 4, 1), 25100.0, 25000.0, OptionType.CALL, quantity=65)

    assert option_before.stt == pytest.approx(0.001 * 6500, rel=1e-12)
    assert option_after.stt == pytest.approx(0.0015 * 6500, rel=1e-12)
    assert future_before.stt == pytest.approx(0.0002 * 1_625_000, rel=1e-12)
    assert future_after.stt == pytest.approx(0.0005 * 1_625_000, rel=1e-12)
    assert exercise_before.stt == pytest.approx(0.00125 * 100 * 65, rel=1e-12)
    assert exercise_after.stt == pytest.approx(0.0015 * 100 * 65, rel=1e-12)
    assert option_before.exchange_charge == pytest.approx(option_after.exchange_charge, rel=1e-12)


def test_exchange_charge_and_levy_change_on_2026_03_01() -> None:
    option_before = compute_costs(Instrument.OPTION, Side.BUY, date(2026, 2, 28), 100.0, 65)
    option_after = compute_costs(Instrument.OPTION, Side.BUY, date(2026, 3, 1), 100.0, 65)
    future_before = compute_costs(Instrument.FUTURE, Side.BUY, date(2026, 2, 28), 25000.0, 65)
    future_after = compute_costs(Instrument.FUTURE, Side.BUY, date(2026, 3, 1), 25000.0, 65)

    assert option_before.exchange_charge == pytest.approx(0.0003503 * 6500, rel=1e-12)
    assert option_after.exchange_charge == pytest.approx(0.0003553 * 6500, rel=1e-12)
    assert future_before.exchange_charge == pytest.approx(0.0000173 * 1_625_000, rel=1e-12)
    assert future_after.exchange_charge == pytest.approx(0.0000183 * 1_625_000, rel=1e-12)
    assert option_before.ipft == pytest.approx(0.000005 * 6500, rel=1e-12)
    assert option_after.ipft == pytest.approx(0.000000001 * 6500, rel=1e-12)
    assert future_before.ipft == pytest.approx(0.000001 * 1_625_000, rel=1e-12)
    assert future_after.ipft == pytest.approx(0.000000001 * 1_625_000, rel=1e-12)


def test_stamp_duty_starts_on_2020_07_01_for_buyers_only() -> None:
    option_before = compute_costs(Instrument.OPTION, Side.BUY, date(2020, 6, 30), 100.0, 75)
    option_after = compute_costs(Instrument.OPTION, Side.BUY, date(2020, 7, 1), 100.0, 75)
    future_before = compute_costs(Instrument.FUTURE, Side.BUY, date(2020, 6, 30), 10000.0, 75)
    future_after = compute_costs(Instrument.FUTURE, Side.BUY, date(2020, 7, 1), 10000.0, 75)
    seller_after = compute_costs(Instrument.FUTURE, Side.SELL, date(2020, 7, 1), 10000.0, 75)

    assert option_before.stamp_duty == 0.0
    assert option_after.stamp_duty == pytest.approx(0.00003 * 7500, rel=1e-12)
    assert future_before.stamp_duty == 0.0
    assert future_after.stamp_duty == pytest.approx(0.00002 * 750_000, rel=1e-12)
    assert seller_after.stamp_duty == 0.0


def test_gst_rate_is_service_tax_before_2017_07_01() -> None:
    before = compute_costs(Instrument.OPTION, Side.BUY, date(2017, 6, 30), 100.0, 75, brokerage=20.0)
    after = compute_costs(Instrument.OPTION, Side.BUY, date(2017, 7, 1), 100.0, 75, brokerage=20.0)

    fees = before.exchange_charge + before.sebi_fee + before.ipft
    assert before.gst == pytest.approx(0.15 * (20.0 + fees), rel=1e-12)
    assert after.gst == pytest.approx(0.18 * (20.0 + fees), rel=1e-12)


# --------------------------------------------------------------- invariants


@pytest.mark.parametrize("on", SAMPLE_DAYS)
def test_every_item_is_non_negative(on: date) -> None:
    for result in _all_breakdowns(on):
        for name in (*ITEM_NAMES, "total", "turnover"):
            assert getattr(result, name) >= 0.0, name


@pytest.mark.parametrize("on", SAMPLE_DAYS)
def test_total_equals_sum_of_items(on: date) -> None:
    for result in _all_breakdowns(on):
        items = sum(getattr(result, name) for name in ITEM_NAMES)

        assert result.total == pytest.approx(items, rel=1e-12, abs=1e-12)


@pytest.mark.parametrize("on", SAMPLE_DAYS)
def test_statutory_items_are_linear_in_quantity(on: date) -> None:
    singles = _all_breakdowns(on, quantity=65)
    triples = _all_breakdowns(on, quantity=195)

    for single, triple in zip(singles, triples, strict=True):
        for name in ("stt", "exchange_charge", "sebi_fee", "ipft", "stamp_duty", "turnover"):
            expected = 3 * getattr(single, name)
            assert getattr(triple, name) == pytest.approx(expected, rel=1e-12, abs=1e-15), name


def test_total_is_linear_in_quantity_without_brokerage() -> None:
    single = compute_costs(Instrument.OPTION, Side.SELL, GOLDEN_DAY, 150.0, 65)
    double = compute_costs(Instrument.OPTION, Side.SELL, GOLDEN_DAY, 150.0, 130)

    assert double.total == pytest.approx(2 * single.total, rel=1e-12)


@pytest.mark.parametrize("on", SAMPLE_DAYS)
@pytest.mark.parametrize(("instrument", "price"), [(Instrument.OPTION, 150.0), (Instrument.FUTURE, 25000.0)])
def test_buyer_pays_no_stt_on_purchase(on: date, instrument: Instrument, price: float) -> None:
    result = compute_costs(instrument, Side.BUY, on, price, 65, brokerage=20.0)

    assert result.stt == 0.0


@pytest.mark.parametrize("on", SAMPLE_DAYS)
@pytest.mark.parametrize(
    ("settlement", "option_type"),
    [
        (24900.0, OptionType.CALL),
        (25000.0, OptionType.CALL),
        (25100.0, OptionType.PUT),
        (25000.0, OptionType.PUT),
    ],
)
def test_exercise_out_of_the_money_costs_zero(on: date, settlement: float, option_type: OptionType) -> None:
    result = _exercise(on, settlement, 25000.0, option_type, quantity=65)

    assert result.stt == 0.0
    assert result.total == 0.0


def test_exercise_charges_no_fees_or_stamp_duty_but_gst_on_brokerage() -> None:
    result = compute_costs(
        Instrument.OPTION,
        Side.EXERCISE,
        GOLDEN_DAY,
        price=10.0,
        quantity=65,
        brokerage=20.0,
        settlement_price=25100.0,
        strike=25000.0,
        option_type=OptionType.CALL,
    )

    assert result.exchange_charge == 0.0
    assert result.sebi_fee == 0.0
    assert result.ipft == 0.0
    assert result.stamp_duty == 0.0
    assert result.gst == pytest.approx(0.18 * 20.0, rel=1e-12)
    assert result.stt == pytest.approx(0.0015 * 100.0 * 65, rel=1e-12)


def test_engine_does_not_round() -> None:
    result = compute_costs(Instrument.OPTION, Side.SELL, GOLDEN_DAY, 0.05, 1)

    assert result.ipft == pytest.approx(0.05 * 0.000000001, rel=1e-12)
    assert result.ipft > 0.0


# ------------------------------------------------------------------ helpers


def test_intrinsic_value_is_floored_at_zero() -> None:
    assert intrinsic_value(OptionType.CALL, settlement_price=105.0, strike=100.0) == 5.0
    assert intrinsic_value(OptionType.CALL, settlement_price=95.0, strike=100.0) == 0.0
    assert intrinsic_value(OptionType.PUT, settlement_price=95.0, strike=100.0) == 5.0
    assert intrinsic_value(OptionType.PUT, settlement_price=105.0, strike=100.0) == 0.0


def test_exercise_stt_matches_compute_costs(table: RegimeTable) -> None:
    snapshot = table.at(date(2019, 8, 29))

    tax = exercise_stt(
        snapshot, settlement_price=27305.0, strike=27300.0, option_type=OptionType.CALL, quantity=20
    )

    assert tax == pytest.approx(0.00125 * 27305.0 * 20, rel=1e-12)
    assert tax == _exercise(date(2019, 8, 29), 27305.0, 27300.0, OptionType.CALL, quantity=20).stt


# --------------------------------------------------------------- validation


@pytest.mark.parametrize("price", [0.0, -1.0, float("nan"), float("inf")])
def test_rejects_non_positive_or_non_finite_price(price: float) -> None:
    with pytest.raises(ValueError, match="price"):
        compute_costs(Instrument.OPTION, Side.SELL, GOLDEN_DAY, price, 65)


@pytest.mark.parametrize("quantity", [0, -65, 1.5, True])
def test_rejects_non_positive_or_non_integer_quantity(quantity: object) -> None:
    with pytest.raises(ValueError, match="quantity"):
        compute_costs(Instrument.OPTION, Side.SELL, GOLDEN_DAY, 150.0, quantity)  # type: ignore[arg-type]


@pytest.mark.parametrize("brokerage", [-0.01, float("nan")])
def test_rejects_negative_brokerage(brokerage: float) -> None:
    with pytest.raises(ValueError, match="brokerage"):
        compute_costs(Instrument.OPTION, Side.SELL, GOLDEN_DAY, 150.0, 65, brokerage=brokerage)


def test_rejects_exercise_of_a_future() -> None:
    with pytest.raises(ValueError, match="OPTION"):
        compute_costs(
            Instrument.FUTURE,
            Side.EXERCISE,
            GOLDEN_DAY,
            25000.0,
            65,
            settlement_price=25100.0,
            strike=25000.0,
            option_type=OptionType.CALL,
        )


@pytest.mark.parametrize("missing", ["settlement_price", "strike", "option_type"])
def test_rejects_exercise_without_required_arguments(missing: str) -> None:
    arguments: dict[str, object] = {
        "settlement_price": 25100.0,
        "strike": 25000.0,
        "option_type": OptionType.CALL,
        missing: None,
    }
    trade = (Instrument.OPTION, Side.EXERCISE, GOLDEN_DAY, 10.0, 65)

    with pytest.raises(ValueError, match=missing):
        compute_costs(*trade, **arguments)  # type: ignore[arg-type]


def test_rejects_non_positive_settlement_price_on_exercise() -> None:
    with pytest.raises(ValueError, match="settlement_price"):
        compute_costs(
            Instrument.OPTION,
            Side.EXERCISE,
            GOLDEN_DAY,
            10.0,
            65,
            settlement_price=0.0,
            strike=25000.0,
            option_type=OptionType.CALL,
        )


def test_rejects_plain_strings_in_place_of_enums() -> None:
    with pytest.raises(ValueError, match="instrument"):
        compute_costs("option", Side.SELL, GOLDEN_DAY, 150.0, 65)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="side"):
        compute_costs(Instrument.OPTION, "sell", GOLDEN_DAY, 150.0, 65)  # type: ignore[arg-type]


def test_rejects_date_before_coverage() -> None:
    with pytest.raises(ValueError, match="2016-06-01"):
        compute_costs(Instrument.OPTION, Side.SELL, date(2015, 1, 1), 150.0, 65)
