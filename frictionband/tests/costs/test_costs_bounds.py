"""Statutory no-arbitrage bounds: parity band, box bound, exercise-or-sell."""

from __future__ import annotations

import dataclasses
from collections.abc import Callable
from datetime import date

import pytest

from frictionband.costs import (
    ExerciseChoice,
    OptionType,
    RegimeTable,
    Side,
    box_bound,
    exercise_or_sell,
    parity_bounds,
)

ZeroTable = Callable[[str], RegimeTable]
PRE_2019_PAIR = {"future": 11000.0, "strike": 11000.0, "call": 150.0, "put": 150.0}
BAND_DAYS = (
    date(2016, 6, 1),
    date(2019, 8, 30),
    date(2019, 9, 2),
    date(2022, 1, 3),
    date(2025, 12, 1),
    date(2026, 5, 1),
)


# ------------------------------------------------------------ parity bounds


def test_parity_bounds_atm_pair_on_2026_05_01_fall_in_sanity_range() -> None:
    lower, upper = parity_bounds(
        date(2026, 5, 1), future=25000.0, strike=25000.0, call=400.0, put=400.0, long_future_exit_taxed=False
    )

    assert -2.5 <= lower <= -1.5
    assert 13.5 <= upper <= 15.5


def test_parity_bounds_atm_pair_on_2025_12_01_fall_in_sanity_range() -> None:
    lower, upper = parity_bounds(
        date(2025, 12, 1), future=25000.0, strike=25000.0, call=400.0, put=400.0, long_future_exit_taxed=False
    )

    assert -2.2 <= lower <= -1.2
    assert 6.0 <= upper <= 7.5


def test_parity_upper_bound_matches_leg_by_leg_sum_on_2026_05_01() -> None:
    future, call, put = 25000.0, 400.0, 380.0
    futures_sale = (0.0005 + 0.0000183 + 0.000001 + 0.000000001) * future
    put_sale = (0.0015 + 0.0003553 + 0.000001 + 0.000000001) * put
    call_purchase = (0.0003553 + 0.000001 + 0.000000001 + 0.00003) * call
    call_exercise = 0.0015 * call

    _, upper = parity_bounds(
        date(2026, 5, 1), future=future, strike=25000.0, call=call, put=put, long_future_exit_taxed=False
    )

    assert upper == pytest.approx(futures_sale + put_sale + call_purchase + call_exercise, rel=1e-12)


def test_parity_lower_bound_matches_leg_by_leg_sum_on_2026_05_01() -> None:
    future, call, put = 25000.0, 400.0, 380.0
    call_sale = (0.0015 + 0.0003553 + 0.000001 + 0.000000001) * call
    put_purchase = (0.0003553 + 0.000001 + 0.000000001 + 0.00003) * put
    futures_purchase = (0.0000183 + 0.000001 + 0.000000001 + 0.00002) * future
    put_exercise = 0.0015 * put

    lower, _ = parity_bounds(
        date(2026, 5, 1), future=future, strike=25000.0, call=call, put=put, long_future_exit_taxed=False
    )

    assert lower == pytest.approx(-(call_sale + put_purchase + futures_purchase + put_exercise), rel=1e-12)


def test_taxing_the_long_future_exit_widens_only_the_lower_bound() -> None:
    arguments = {"future": 25000.0, "strike": 25000.0, "call": 400.0, "put": 400.0}

    untaxed_lower, untaxed_upper = parity_bounds(date(2026, 5, 1), long_future_exit_taxed=False, **arguments)
    taxed_lower, taxed_upper = parity_bounds(date(2026, 5, 1), long_future_exit_taxed=True, **arguments)

    assert taxed_upper == untaxed_upper
    assert taxed_lower == pytest.approx(untaxed_lower - 0.0005 * 25000.0, rel=1e-12)


def test_settlement_base_uses_futures_price_times_exercise_probability() -> None:
    arguments = {**PRE_2019_PAIR, "long_future_exit_taxed": False}

    never_lower, never_upper = parity_bounds(date(2019, 8, 1), exercise_probability=0.0, **arguments)
    half_lower, half_upper = parity_bounds(date(2019, 8, 1), **arguments)
    always_lower, always_upper = parity_bounds(date(2019, 8, 1), exercise_probability=1.0, **arguments)

    assert half_upper - never_upper == pytest.approx(0.00125 * 11000.0 * 0.5, rel=1e-9)
    assert always_upper - never_upper == pytest.approx(0.00125 * 11000.0, rel=1e-9)
    assert never_lower - half_lower == pytest.approx(0.00125 * 11000.0 * 0.5, rel=1e-9)
    assert never_lower - always_lower == pytest.approx(0.00125 * 11000.0, rel=1e-9)


def test_intrinsic_base_ignores_exercise_probability() -> None:
    arguments = {**PRE_2019_PAIR, "long_future_exit_taxed": False}

    low = parity_bounds(date(2019, 9, 2), exercise_probability=0.1, **arguments)
    high = parity_bounds(date(2019, 9, 2), exercise_probability=0.9, **arguments)

    assert low == high


@pytest.mark.parametrize("on", BAND_DAYS)
def test_parity_band_always_contains_zero(on: date) -> None:
    lower, upper = parity_bounds(
        on, future=25000.0, strike=24500.0, call=700.0, put=180.0, long_future_exit_taxed=True
    )

    assert lower < 0.0 < upper


@pytest.mark.parametrize("base", ["settlement", "intrinsic"])
@pytest.mark.parametrize("exit_taxed", [False, True])
def test_zero_rates_collapse_parity_bounds_to_zero(
    zero_table_for: ZeroTable, base: str, exit_taxed: bool
) -> None:
    table = zero_table_for(base)

    bounds = parity_bounds(
        date(2024, 1, 1),
        future=25000.0,
        strike=25000.0,
        call=400.0,
        put=400.0,
        long_future_exit_taxed=exit_taxed,
        table=table,
    )

    assert bounds == (0.0, 0.0)


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("future", 0.0),
        ("future", float("nan")),
        ("strike", -1.0),
        ("call", -0.05),
        ("put", float("inf")),
        ("exercise_probability", 1.5),
        ("exercise_probability", -0.1),
    ],
)
def test_parity_bounds_reject_bad_inputs(name: str, value: float) -> None:
    arguments: dict[str, float] = {"future": 25000.0, "strike": 25000.0, "call": 400.0, "put": 400.0}
    arguments[name] = value

    with pytest.raises(ValueError, match=name):
        parity_bounds(date(2026, 5, 1), long_future_exit_taxed=False, **arguments)


# ---------------------------------------------------------------- box bound


@pytest.mark.parametrize("on", [date(2016, 6, 1), date(2018, 5, 15), date(2019, 8, 31)])
def test_box_bound_is_twice_exercise_rate_times_spot_before_2019_09_01(on: date) -> None:
    spot = 11023.25

    bound = box_bound(on, spot=spot, lower_strike=10900.0, upper_strike=11100.0)

    assert bound == pytest.approx(2 * 0.00125 * spot, rel=1e-12)


@pytest.mark.parametrize(
    ("spot", "legs_exercised"),
    [(10900.0, 1), (10900.05, 2), (11000.0, 2), (11099.95, 2), (11100.0, 1)],
)
def test_box_bound_on_the_settlement_base_taxes_only_legs_strictly_in_the_money(
    spot: float, legs_exercised: int
) -> None:
    bound = box_bound(date(2019, 8, 29), spot=spot, lower_strike=10900.0, upper_strike=11100.0)

    assert bound == pytest.approx(legs_exercised * 0.00125 * spot, rel=1e-12)


@pytest.mark.parametrize("spot", [10900.0, 11000.0, 11100.0])
def test_box_bound_on_the_intrinsic_base_is_the_same_wherever_spot_sits_between_the_strikes(
    spot: float,
) -> None:
    bound = box_bound(date(2019, 9, 5), spot=spot, lower_strike=10900.0, upper_strike=11100.0)

    assert bound == pytest.approx(0.00125 * 200.0, rel=1e-12)


def test_box_bound_is_exercise_rate_times_strike_gap_from_2019_09_01() -> None:
    bound = box_bound(date(2019, 9, 1), spot=11023.25, lower_strike=10900.0, upper_strike=11100.0)

    assert bound == pytest.approx(0.00125 * 200.0, rel=1e-12)


def test_box_bound_uses_higher_exercise_rate_from_2026_04_01() -> None:
    bound = box_bound(date(2026, 4, 1), spot=25050.0, lower_strike=25000.0, upper_strike=25500.0)

    assert bound == pytest.approx(0.0015 * 500.0, rel=1e-12)


@pytest.mark.parametrize("base", ["settlement", "intrinsic"])
def test_zero_rates_collapse_box_bound_to_zero(zero_table_for: ZeroTable, base: str) -> None:
    bound = box_bound(
        date(2024, 1, 1), spot=25050.0, lower_strike=25000.0, upper_strike=25500.0, table=zero_table_for(base)
    )

    assert bound == 0.0


def test_box_bound_rejects_inverted_strikes() -> None:
    with pytest.raises(ValueError, match="lower_strike"):
        box_bound(date(2026, 4, 1), spot=25050.0, lower_strike=25500.0, upper_strike=25000.0)


@pytest.mark.parametrize("spot", [24999.0, 25501.0])
def test_box_bound_rejects_spot_outside_the_strikes(spot: float) -> None:
    with pytest.raises(ValueError, match="spot"):
        box_bound(date(2026, 4, 1), spot=spot, lower_strike=25000.0, upper_strike=25500.0)


# --------------------------------------------------------- exercise or sell


def test_exercise_is_a_trap_on_2019_08_29_for_a_call_five_points_in_the_money() -> None:
    choice = exercise_or_sell(
        date(2019, 8, 29), spot=27305.0, strike=27300.0, option_type=OptionType.CALL, sale_price=5.0
    )

    assert choice.intrinsic == 5.0
    assert choice.exercise_tax == pytest.approx(0.00125 * 27305.0, rel=1e-12)
    assert choice.exercise_tax == pytest.approx(34.1, abs=0.05)
    assert choice.exercise_tax > choice.intrinsic
    assert choice.net_if_exercised == pytest.approx(5.0 - 34.13125, rel=1e-12)
    assert choice.trap is True
    assert choice.better is Side.SELL


def test_exercise_is_not_a_trap_on_2019_09_05_for_the_same_call() -> None:
    choice = exercise_or_sell(
        date(2019, 9, 5), spot=27305.0, strike=27300.0, option_type=OptionType.CALL, sale_price=5.0
    )

    assert choice.exercise_tax == pytest.approx(0.00125 * 5.0, rel=1e-12)
    assert choice.exercise_tax < choice.intrinsic
    assert choice.net_if_exercised == pytest.approx(5.0 - 0.00625, rel=1e-12)
    assert choice.trap is False


# Seller's rates on premium, copied by hand from the entries of config/regimes.toml in force on each day:
# (day, STT on option sale, exchange charge on options, SEBI fee, investor-protection levy on options).
SELLER_RATES = (
    (date(2019, 9, 5), 0.0005, 0.0005, 0.000001, 0.000000001),
    (date(2023, 6, 1), 0.000625, 0.0005, 0.000001, 0.000005),
    (date(2026, 5, 1), 0.0015, 0.0003553, 0.000001, 0.000000001),
)


@pytest.mark.parametrize(("on", "stt", "exchange_charge", "sebi_fee", "levy"), SELLER_RATES)
def test_sale_side_nets_price_less_every_statutory_charge_a_seller_pays(
    on: date, stt: float, exchange_charge: float, sebi_fee: float, levy: float
) -> None:
    proceeds = 4.0 * 20
    expected_cost = stt * proceeds + exchange_charge * proceeds + sebi_fee * proceeds + levy * proceeds

    choice = exercise_or_sell(
        on, spot=27305.0, strike=27300.0, option_type=OptionType.CALL, sale_price=4.0, quantity=20
    )

    assert choice.sale_cost == pytest.approx(expected_cost, rel=1e-12)
    assert choice.sale_cost > (stt + exchange_charge) * proceeds          # the two small fees are counted
    assert choice.net_if_sold == pytest.approx(proceeds - expected_cost, rel=1e-12)


def test_sale_cost_on_2019_09_05_is_the_hand_computed_figure() -> None:
    choice = exercise_or_sell(
        date(2019, 9, 5),
        spot=27305.0,
        strike=27300.0,
        option_type=OptionType.CALL,
        sale_price=4.0,
        quantity=20,
    )

    assert choice.sale_cost == pytest.approx(0.08008008, rel=1e-9)        # 0.1001001% of Rs 80
    assert choice.net_if_sold == pytest.approx(79.91991992, rel=1e-9)
    assert choice.intrinsic == 100.0
    assert choice.net_if_exercised == pytest.approx(100.0 - 0.00125 * 100.0, rel=1e-12)
    assert choice.better is Side.EXERCISE


def test_put_trap_before_2019_09_01() -> None:
    choice = exercise_or_sell(
        date(2019, 8, 29),
        spot=10995.0,
        strike=11000.0,
        option_type=OptionType.PUT,
        sale_price=4.5,
        quantity=75,
    )

    assert choice.intrinsic == 375.0
    assert choice.exercise_tax == pytest.approx(0.00125 * 10995.0 * 75, rel=1e-12)
    assert choice.trap is True
    assert choice.better is Side.SELL


def test_out_of_the_money_option_has_no_exercise_tax_and_no_trap() -> None:
    choice = exercise_or_sell(
        date(2019, 8, 29), spot=27295.0, strike=27300.0, option_type=OptionType.CALL, sale_price=0.0
    )

    assert choice.intrinsic == 0.0
    assert choice.exercise_tax == 0.0
    assert choice.net_if_exercised == 0.0
    assert choice.sale_cost == 0.0
    assert choice.net_if_sold == 0.0
    assert choice.trap is False
    assert choice.better is Side.EXERCISE


def test_out_of_the_money_option_with_a_bid_is_better_sold() -> None:
    choice = exercise_or_sell(
        date(2026, 5, 1),
        spot=24990.0,
        strike=25000.0,
        option_type=OptionType.CALL,
        sale_price=0.5,
        quantity=65,
    )

    assert choice.better is Side.SELL
    assert choice.net_if_sold > 0.0


def test_zero_rates_make_exercise_net_exactly_intrinsic(zero_table_for: ZeroTable) -> None:
    choice = exercise_or_sell(
        date(2024, 1, 1),
        spot=27305.0,
        strike=27300.0,
        option_type=OptionType.CALL,
        sale_price=5.0,
        table=zero_table_for("settlement"),
    )

    assert choice.exercise_tax == 0.0
    assert choice.net_if_exercised == 5.0
    assert choice.net_if_sold == 5.0
    assert choice.trap is False


def test_exercise_choice_is_frozen_and_serialisable() -> None:
    choice = exercise_or_sell(
        date(2019, 8, 29), spot=27305.0, strike=27300.0, option_type=OptionType.CALL, sale_price=5.0
    )

    assert isinstance(choice, ExerciseChoice)
    assert choice.as_dict()["better"] == "sell"
    assert choice.as_dict()["trap"] is True
    with pytest.raises(dataclasses.FrozenInstanceError):
        choice.trap = False  # type: ignore[misc]


@pytest.mark.parametrize(
    ("name", "value"),
    [("spot", 0.0), ("strike", -5.0), ("sale_price", -0.05), ("quantity", 0), ("option_type", "call")],
)
def test_exercise_or_sell_rejects_bad_inputs(name: str, value: object) -> None:
    arguments: dict[str, object] = {
        "spot": 27305.0,
        "strike": 27300.0,
        "option_type": OptionType.CALL,
        "sale_price": 5.0,
        "quantity": 1,
    }
    arguments[name] = value

    with pytest.raises(ValueError, match=name):
        exercise_or_sell(date(2019, 8, 29), **arguments)  # type: ignore[arg-type]
