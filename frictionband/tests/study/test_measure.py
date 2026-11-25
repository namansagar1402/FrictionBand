"""Pure measurement functions, checked against hand-computed values."""
from __future__ import annotations

import math

import pytest

from frictionband.study.measure import (
    Band,
    DepthLimit,
    Leg,
    box_discount,
    implied_spot,
    parity_gap,
    quantile,
    retained_interest,
    welch_t,
)

# Spot 10,000 and the old rate 0.125% make one tax charge 12.5 points.
SPOT = 10_000.0
MAIN_BAND = Band(DepthLimit(taxes=3.0), DepthLimit(fraction=0.025))      # 37.5 .. 250 points in the money
INTEREST_BAND = Band(DepthLimit(taxes=1.0), DepthLimit(fraction=0.025))  # 12.5 .. 250 points


def test_implied_spot_is_median_parity_level_of_the_closest_traded_pairs() -> None:
    chain = {
        (100.0, "CE"): Leg(5.5, 10.0, 0.0), (100.0, "PE"): Leg(3.0, 10.0, 0.0),   # level 102.5, apart 2.5
        (102.0, "CE"): Leg(4.0, 10.0, 0.0), (102.0, "PE"): Leg(4.2, 10.0, 0.0),   # level 101.8, apart 0.2
        (104.0, "CE"): Leg(2.9, 10.0, 0.0), (104.0, "PE"): Leg(5.0, 10.0, 0.0),   # level 101.9, apart 2.1
    }

    assert implied_spot(chain) == pytest.approx(101.9)
    assert implied_spot(chain, strikes=1) == pytest.approx(101.8)
    assert implied_spot(chain, strikes=2) == pytest.approx(101.85)


def test_implied_spot_ignores_strikes_where_either_leg_did_not_trade() -> None:
    chain = {
        (100.0, "CE"): Leg(5.0, 10.0, 0.0), (100.0, "PE"): Leg(3.0, 10.0, 0.0),   # level 102
        (102.0, "CE"): Leg(4.0, 10.0, 0.0), (102.0, "PE"): Leg(4.0, 0.0, 0.0),    # put untraded
        (104.0, "CE"): Leg(2.0, 0.0, 0.0), (104.0, "PE"): Leg(2.0, 10.0, 0.0),    # call untraded
        (106.0, "CE"): Leg(1.0, 10.0, 0.0),                                       # no put listed
    }

    assert implied_spot(chain) == pytest.approx(102.0)


def test_implied_spot_is_nan_without_any_traded_pair() -> None:
    assert math.isnan(implied_spot({}))
    assert math.isnan(implied_spot({(100.0, "CE"): Leg(5.0, 10.0, 0.0)}))


def test_box_discount_matches_hand_computed_chain() -> None:
    chain = {
        (9900.0, "CE"): Leg(95.0, 500.0, 0.0),     # depth 100
        (9800.0, "CE"): Leg(190.0, 200.0, 0.0),    # depth 200
        (10100.0, "PE"): Leg(96.0, 400.0, 0.0),    # depth 100
        (10200.0, "PE"): Leg(191.0, 100.0, 0.0),   # depth 200, volume exactly at the minimum
        (9990.0, "CE"): Leg(11.0, 900.0, 0.0),     # depth 10: shallower than three taxes
        (9700.0, "CE"): Leg(290.0, 900.0, 0.0),    # depth 300: deeper than 2.5%
        (10150.0, "PE"): Leg(140.0, 99.0, 0.0),    # too thin
        (9850.0, "CE"): Leg(0.0, 900.0, 0.0),      # no price
        (10100.0, "CE"): Leg(1.0, 900.0, 0.0),     # out of the money
    }

    result = box_discount(chain, SPOT, MAIN_BAND)

    # mean put strike 10150 - mean call strike 9850 - mean call 142.5 - mean put 143.5
    assert result.box == pytest.approx(14.0)
    assert (result.n_calls, result.n_puts) == (2, 2)


def test_box_discount_includes_legs_exactly_on_the_band_edges() -> None:
    chain = {
        (SPOT - 37.5, "CE"): Leg(37.0, 100.0, 0.0),
        (SPOT + 250.0, "PE"): Leg(249.0, 100.0, 0.0),
    }

    result = box_discount(chain, SPOT, MAIN_BAND)

    assert result.box == pytest.approx(287.5 - 37.0 - 249.0)


def test_box_discount_is_nan_when_one_side_has_no_eligible_leg() -> None:
    chain = {(9900.0, "CE"): Leg(95.0, 500.0, 0.0)}

    result = box_discount(chain, SPOT, MAIN_BAND)

    assert math.isnan(result.box)
    assert (result.n_calls, result.n_puts) == (1, 0)


def test_retained_interest_in_the_money_is_share_of_previous_day_open_interest() -> None:
    today = {
        (9900.0, "CE"): Leg(95.0, 1.0, 100.0),
        (10100.0, "PE"): Leg(96.0, 1.0, 300.0),
        (10100.0, "CE"): Leg(0.05, 1.0, 1500.0),
        (9900.0, "PE"): Leg(0.05, 1.0, 900.0),
        (9950.0, "CE"): Leg(45.0, 1.0, 777.0),     # listed today only: no previous interest
        (9995.0, "CE"): Leg(5.0, 1.0, 5000.0),     # depth 5: inside one tax of the money
    }
    prior = {
        (9900.0, "CE"): Leg(90.0, 1.0, 1000.0),
        (10100.0, "PE"): Leg(99.0, 1.0, 1000.0),
        (10100.0, "CE"): Leg(20.0, 1.0, 1000.0),
        (9900.0, "PE"): Leg(25.0, 1.0, 1000.0),
        (9995.0, "CE"): Leg(40.0, 1.0, 1000.0),
    }

    in_the_money = retained_interest(today, prior, SPOT, True, INTEREST_BAND)
    out_of_the_money = retained_interest(today, prior, SPOT, False, INTEREST_BAND)

    assert in_the_money == pytest.approx(400.0 / 2000.0)
    assert out_of_the_money == pytest.approx(2400.0 / 2000.0)


def test_retained_interest_is_nan_without_previous_open_interest() -> None:
    today = {(9900.0, "CE"): Leg(95.0, 1.0, 100.0)}

    assert math.isnan(retained_interest(today, {}, SPOT, True, INTEREST_BAND))


def test_parity_gap_is_zero_when_future_equals_synthetic_forward() -> None:
    gap = parity_gap(future=25_010.0, strike=25_000.0, call=110.0, put=100.0, rate=0.0, years=0.1)

    assert gap == pytest.approx(0.0)


def test_parity_gap_is_positive_when_future_is_above_the_synthetic() -> None:
    gap = parity_gap(future=25_020.0, strike=25_000.0, call=110.0, put=100.0, rate=0.0, years=0.1)

    assert gap == pytest.approx(10.0)


def test_parity_gap_compounds_the_option_leg_at_the_given_rate() -> None:
    years = 30 / 365

    gap = parity_gap(future=25_010.0, strike=25_000.0, call=110.0, put=100.0, rate=0.055, years=years)

    assert gap == pytest.approx(10.0 - 10.0 * math.exp(0.055 * years))
    assert gap < 0


def test_quantile_interpolates_linearly_between_order_statistics() -> None:
    values = [4.0, 1.0, 3.0, 2.0]

    assert quantile(values, 0.0) == 1.0
    assert quantile(values, 1.0) == 4.0
    assert quantile(values, 0.5) == pytest.approx(2.5)
    assert quantile(values, 0.2) == pytest.approx(1.6)
    assert values == [4.0, 1.0, 3.0, 2.0]


def test_quantile_of_nothing_is_nan() -> None:
    assert math.isnan(quantile([], 0.5))


def test_welch_t_matches_hand_computed_value() -> None:
    statistic = welch_t([1.0, 2.0, 3.0], [2.0, 3.0, 4.0])

    assert statistic == pytest.approx(-1.0 / math.sqrt(2.0 / 3.0))


def test_welch_t_is_nan_for_tiny_or_constant_samples() -> None:
    assert math.isnan(welch_t([1.0], [2.0, 3.0]))
    assert math.isnan(welch_t([1.0, 1.0], [2.0, 2.0]))
